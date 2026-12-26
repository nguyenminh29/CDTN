"""P4 resource routes."""
from fastapi import APIRouter,Depends,Header,Request
from fastapi.responses import JSONResponse
from app.core.auth import require
from app.schemas.http import Capacity,Availability,SkillUpdate
from app.services.commands import execute
from app.services.resources import resource_auth,change_resource,resource_json
from app.modules.resources.queries import workload
from app.modules.policies.router import install_policies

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
        def auth(c,current):
            resource = resource_auth(c,current,tid,'resource.manage',own=kind=='availability')
            if resource['department_id'] != 1:
                from app.shared.errors import DomainError
                raise DomainError(404,'TECHNICIAN_NOT_FOUND')
            return resource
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
    app.include_router(r)
    install_policies(app,actor,engine,settings,resource_json)
