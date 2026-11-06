"""HTTP adapter. All writes delegate to transaction services."""
from typing import Annotated
from uuid import uuid4
from fastapi import APIRouter,Depends,Header,Request,Query
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer,HTTPAuthorizationCredentials
from pydantic import BaseModel,ConfigDict,Field
from sqlalchemy import select
from app.core.auth import *

class Login(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=False)
    email:str=Field(min_length=3,max_length=254)
    password:str=Field(min_length=1,max_length=255)

bearer=HTTPBearer(auto_error=False)

def install_api(app,database,settings):
    app.state.database=database
    app.state.settings=settings
    @app.middleware('http')
    async def correlation(request,call_next):
        request.state.correlation_id=str(uuid4())
        response=await call_next(request)
        response.headers['X-Correlation-ID']=request.state.correlation_id
        return response
    @app.exception_handler(DomainError)
    async def domain_error(request,exc):
        return JSONResponse(status_code=exc.status,content={'error':{'code':exc.code,'message':exc.message,
            'reasons':list(exc.reasons),'correlation_id':request.state.correlation_id}})
    from fastapi.exceptions import RequestValidationError
    @app.exception_handler(RequestValidationError)
    async def invalid_request(request,exc):
        return JSONResponse(status_code=422,content={'error':{'code':'INVALID_PAYLOAD','message':'Dữ liệu không hợp lệ.',
            'reasons':[],'correlation_id':request.state.correlation_id}})
    from zoneinfo import ZoneInfoNotFoundError
    @app.exception_handler(ZoneInfoNotFoundError)
    async def invalid_timezone(request,exc):
        return JSONResponse(status_code=422,content={'error':{'code':'INVALID_TIMEZONE','message':'Múi giờ không hợp lệ.',
            'reasons':[],'correlation_id':request.state.correlation_id}})
    from sqlalchemy.exc import SQLAlchemyError
    @app.exception_handler(SQLAlchemyError)
    async def unavailable(request,exc):
        return JSONResponse(status_code=503,content={'error':{'code':'DATABASE_OPERATION_FAILED','message':'Không thể hoàn tất thao tác dữ liệu.',
            'reasons':[],'correlation_id':request.state.correlation_id}})
    def engine():
        e=app.state.database.engine
        if e is None: raise DomainError(503,'DATABASE_UNCONFIGURED')
        return e
    def actor(credentials:HTTPAuthorizationCredentials|None=Depends(bearer)):
        if credentials is None: raise DomainError(401,'AUTH_REQUIRED')
        uid=decode_token(credentials.credentials,settings)
        with engine().connect() as c: return principal(c,uid)
    router=APIRouter(prefix='/api/v1')
    @router.post('/auth/token')
    def authenticate(payload:Login):
        with engine().connect() as c: return login(c,payload.email.strip(),payload.password,settings)
    @router.get('/users/me')
    def me(p=Depends(actor)):
        return {'id':p.id,'email':p.email,'roles':sorted(p.roles),'permissions':sorted(p.permissions)}
    app.include_router(router)
    from app.api.resources import install_resources
    install_resources(app,actor,engine,settings)
    from app.api.tickets import install_tickets
    install_tickets(app,actor,engine,settings)
    # Later P4 routers use the same current principal dependency.
    return router,actor,engine



