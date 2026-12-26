"""Lifecycle HTTP adapter; all authority and mutation logic lives in the service."""
from fastapi import APIRouter, Depends, Header, Request
from fastapi.responses import JSONResponse

from app.modules.tickets.schemas import (AcceptTicket, ConfirmClose, ConfirmInformation,
    ReopenRequest, RequestInformation, ResolveTicket, StartTicket, TicketProgress, UnableTicket)
from app.modules.tickets.service import LifecycleService


def install_lifecycle(app,actor,engine,settings):
    router = APIRouter(prefix='/api/v1/tickets',tags=['ticket-lifecycle'])

    def run(action,tid,p,payload,request,key):
        status,body = LifecycleService(engine(),settings).command(p.id,tid,action,key,payload,request.state.correlation_id)
        return JSONResponse(status_code=status,content=body)

    @router.post('/{tid}/accept')
    def accept(tid:int,payload:AcceptTicket,request:Request,p=Depends(actor),key:str=Header(alias='Idempotency-Key')):
        return run('accept',tid,p,payload,request,key)

    @router.post('/{tid}/start')
    def start(tid:int,payload:StartTicket,request:Request,p=Depends(actor),key:str=Header(alias='Idempotency-Key')):
        return run('start',tid,p,payload,request,key)

    @router.post('/{tid}/progress')
    def progress(tid:int,payload:TicketProgress,request:Request,p=Depends(actor),key:str=Header(alias='Idempotency-Key')):
        return run('progress',tid,p,payload,request,key)

    @router.post('/{tid}/request-info')
    def request_info(tid:int,payload:RequestInformation,request:Request,p=Depends(actor),key:str=Header(alias='Idempotency-Key')):
        return run('request-info',tid,p,payload,request,key)

    @router.post('/{tid}/resolve')
    def resolve(tid:int,payload:ResolveTicket,request:Request,p=Depends(actor),key:str=Header(alias='Idempotency-Key')):
        return run('resolve',tid,p,payload,request,key)

    @router.post('/{tid}/unable')
    def unable(tid:int,payload:UnableTicket,request:Request,p=Depends(actor),key:str=Header(alias='Idempotency-Key')):
        return run('unable',tid,p,payload,request,key)

    @router.post('/{tid}/confirm-close')
    def close(tid:int,payload:ConfirmClose,request:Request,p=Depends(actor),key:str=Header(alias='Idempotency-Key')):
        return run('confirm-close',tid,p,payload,request,key)

    @router.post('/{tid}/reopen', status_code=202)
    def reopen(tid:int,payload:ReopenRequest,request:Request,p=Depends(actor),key:str=Header(alias='Idempotency-Key')):
        return run('reopen',tid,p,payload,request,key)

    @router.post('/{tid}/confirm-information')
    def confirm_information(tid:int,payload:ConfirmInformation,request:Request,p=Depends(actor),key:str=Header(alias='Idempotency-Key')):
        return run('confirm-information',tid,p,payload,request,key)

    app.include_router(router)
