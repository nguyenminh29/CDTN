"""P4 resource routes."""
from fastapi import APIRouter,Depends,Header,Request
from fastapi.responses import JSONResponse
from sqlalchemy import select
from app.core.auth import require,DomainError
from app.models import policies
from app.schemas.http import Capacity,Availability,SkillUpdate,PolicyCreate,Activate
from app.services.commands import execute
from app.services.resources import *

def install_resources(app,actor,engine,settings):
    r=APIRouter(prefix='/api/v1')
    def result(v): return JSONResponse(status_code=v[0],content=v[1])
    @r.get('/technicians/workload')
    def read_workload(p=Depends(actor)):
        if 'resource.read' not in p.permissions: require(p,'resource.read_own')
        with engine().connect() as c:
            rows=workload(c)
            if 'resource.read' not in p.permissions: rows=[row for row in rows if row['user_id']==p.id]
            return resource_json({'items':rows})
    def resource_command(kind,tid,p,payload,request,key):
        def auth(c,current): return resource_auth(c,current,tid,'resource.manage' if kind!='availability' else 'resource.manage',own=kind=='availability')
        return result(execute(engine(),settings,p.id,f'technicians:{tid}:{kind}',key,payload.model_dump(mode='json'),auth,
            lambda c,current,t:change_resource(c,current,t,kind,payload,request.state.correlation_id),technician_ids=(tid,)))
    @r.put('/technicians/{tid}/capacity')
    def capacity(tid:int,payload:Capacity,request:Request,p=Depends(actor),key:str=Header(alias='Idempotency-Key')):
        return resource_command('capacity',tid,p,payload,request,key)
    @r.put('/technicians/{tid}/availability')
    def availability(tid:int,payload:Availability,request:Request,p=Depends(actor),key:str=Header(alias='Idempotency-Key')):
        return resource_command('availability',tid,p,payload,request,key)
    @r.put('/technicians/{tid}/skills')
    def skills_command(tid:int,payload:SkillUpdate,request:Request,p=Depends(actor),key:str=Header(alias='Idempotency-Key')):
        return resource_command('skills',tid,p,payload,request,key)
    @r.get('/policies')
    def read_policies(p=Depends(actor)):
        require(p,'policy.read')
        with engine().connect() as c:
            return resource_json({'items':[dict(x) for x in c.execute(select(policies).order_by(policies.c.id)).mappings()]})
    @r.post('/policies')
    def add_policy(payload:PolicyCreate,request:Request,p=Depends(actor),key:str=Header(alias='Idempotency-Key')):
        return result(execute(engine(),settings,p.id,'policies:create',key,payload.model_dump(mode='json'),
            lambda c,current:require(current,'policy.manage'),lambda c,current,_:create_policy(c,current,payload,request.state.correlation_id)))
    @r.post('/policies/{pid}/activate')
    def activate(pid:int,payload:Activate,request:Request,p=Depends(actor),key:str=Header(alias='Idempotency-Key')):
        return result(execute(engine(),settings,p.id,f'policies:{pid}:activate',key,payload.model_dump(mode='json'),
            lambda c,current:require(current,'policy.manage'),lambda c,current,_:activate_policy(c,current,pid,payload,request.state.correlation_id)))
    app.include_router(r)

