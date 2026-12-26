from app.modules.tickets.service_filter import ServiceFilter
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
from app.modules.tickets.queries import list_tickets, resolved_team_history, similar_resolved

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
                status:TicketStatus|None=None,priority:Priority|None=None,mine:bool=False,assigned:bool=False,review:bool=False,
                q:str=Query("",max_length=200),resolved_only:bool=False,service:ServiceFilter|None=None):
        with engine().connect() as c:
            return resource_json(list_tickets(c,p,page,page_size,status,priority,mine,assigned,review,q,resolved_only,service))
    @r.get('/resolved-ticket-history')
    def team_history(p=Depends(actor),q:str=Query('',max_length=200),
                     page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),service:ServiceFilter|None=None):
        with engine().connect() as c:
            return resource_json(resolved_team_history(c,p,q,page,page_size,service))
    @r.get('/tickets/{tid}/similar-resolved')
    def similar_history(tid:int,p=Depends(actor),limit:int=Query(5,ge=1,le=10)):
        with engine().connect() as c:
            return resource_json(similar_resolved(c,p,tid,limit))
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
