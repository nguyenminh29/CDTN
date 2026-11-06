"""Ticket APIs up to reception/comments; worker and auto-dispatch are outside P4."""
from fastapi import APIRouter,Depends,Request,Header,Query
from fastapi.responses import JSONResponse
from sqlalchemy import select,func,exists
from app.models import tickets,assignments,reviews,technicians
from app.schemas.contracts import CreateTicket
from app.schemas.http import Supplement,Comment
from app.schemas.enums import TicketStatus,Priority
from app.core.auth import scope,require,get_ticket
from app.services.commands import execute
from app.services.tickets import *

def install_tickets(app,actor,engine,settings):
    r=APIRouter(prefix='/api/v1')
    def result(value): return JSONResponse(status_code=value[0],content=value[1])
    @r.post('/tickets',status_code=201)
    def create(payload:CreateTicket,request:Request,p=Depends(actor),key:str=Header(alias='Idempotency-Key')):
        hint=preliminary_hint(payload.title,payload.description)
        return result(execute(engine(),settings,p.id,'tickets:create',key,payload.model_dump(mode='json'),
            lambda c,current:require(current,'ticket.create'),lambda c,current,_:create_ticket(c,current,payload,request.state.correlation_id,hint)))
    @r.get('/tickets')
    def listing(p=Depends(actor),page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),
                status:TicketStatus|None=None,priority:Priority|None=None,mine:bool=False,assigned:bool=False,review:bool=False):
        with engine().connect() as c:
            q=select(tickets).where(scope(p))
            if status: q=q.where(tickets.c.ticket_status==status.value)
            if priority: q=q.where(tickets.c.priority==priority.value)
            if mine: q=q.where(tickets.c.requester_id==p.id)
            if assigned: q=q.where(exists(select(assignments.c.id).join(technicians,technicians.c.id==assignments.c.technician_id).where(
                assignments.c.ticket_id==tickets.c.id,assignments.c.ended_at.is_(None),technicians.c.user_id==p.id)))
            if review:
                require(p,'dispatch.review')
                q=q.where(exists(select(reviews.c.id).where(reviews.c.ticket_id==tickets.c.id,reviews.c.status.in_(('OPEN','IN_REVIEW')))))
            total=c.execute(select(func.count()).select_from(q.subquery())).scalar_one()
            rows=c.execute(q.order_by(tickets.c.created_at.desc(),tickets.c.id.desc()).offset((page-1)*page_size).limit(page_size)).mappings()
            return resource_json({'items':[public_ticket(t) for t in rows],'total':total,'page':page,'page_size':page_size})
    @r.get('/tickets/{tid}')
    def detail(tid:int,p=Depends(actor)):
        with engine().connect() as c: return ticket_view(c,p,get_ticket(c,p,tid))
    @r.post('/tickets/{tid}/supplements')
    def supplements(tid:int,payload:Supplement,request:Request,p=Depends(actor),key:str=Header(alias='Idempotency-Key')):
        with engine().connect() as c: old=get_ticket(c,p,tid)
        hint=preliminary_hint(payload.title or old['title'],payload.description or old['description'])
        return result(execute(engine(),settings,p.id,f'tickets:{tid}:supplement',key,payload.model_dump(mode='json'),
            lambda c,current:supplement_auth(c,current,tid),lambda c,current,t:supplement(c,current,t,payload,request.state.correlation_id,hint),ticket_ids=(tid,)))
    @r.post('/tickets/{tid}/comments',status_code=201)
    def comment(tid:int,payload:Comment,request:Request,p=Depends(actor),key:str=Header(alias='Idempotency-Key')):
        return result(execute(engine(),settings,p.id,f'tickets:{tid}:comment',key,payload.model_dump(mode='json'),
            lambda c,current:comment_auth(c,current,tid,payload),lambda c,current,t:add_comment(c,current,t,payload,request.state.correlation_id),resource=False))
    @r.get('/tickets/{tid}/comments')
    def comments_get(tid:int,p=Depends(actor),page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100)):
        with engine().connect() as c: return comment_page(c,p,get_ticket(c,p,tid),page,page_size)
    @r.get('/tickets/{tid}/events')
    def events_get(tid:int,p=Depends(actor),page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100)):
        with engine().connect() as c: return event_page(c,p,get_ticket(c,p,tid),page,page_size)
    app.include_router(r)
