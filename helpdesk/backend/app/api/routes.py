"""HTTP adapter. All writes delegate to transaction services."""
from typing import Annotated
from fastapi import APIRouter,Depends,Header,Request,Query
from fastapi.security import HTTPBearer,HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse
from pydantic import BaseModel,ConfigDict,Field
from sqlalchemy import select
from app.core.auth import *
from app.api.middleware import install_correlation_middleware
from app.api.errors import install_error_handlers

class Login(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=False)
    email:str=Field(min_length=3,max_length=254)
    password:str=Field(min_length=1,max_length=255)

bearer=HTTPBearer(auto_error=False)

def install_api(app,database,settings):
    app.state.database=database
    app.state.settings=settings
    install_correlation_middleware(app)
    install_error_handlers(app)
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
    from app.modules.identity.router import install_administration as install_identity_administration
    from app.modules.resources.router import install_administration as install_resource_administration
    install_identity_administration(app,actor,engine,settings)
    install_resource_administration(app,actor,engine,settings)
    from app.api.tickets import install_tickets
    install_tickets(app,actor,engine,settings)
    from app.modules.notifications.router import install_notifications
    install_notifications(app,actor,engine)
    from app.modules.tickets.router import install_lifecycle
    install_lifecycle(app,actor,engine,settings)
    from app.modules.reviews.router import install_review_reads
    install_review_reads(app,actor,engine,router_factory=APIRouter,dependency=Depends,query_parameter=Query)
    from app.modules.dispatch.router import install_candidate_reads
    install_candidate_reads(app,actor,engine,router_factory=APIRouter,dependency=Depends,query_parameter=Query)
    from app.modules.reviews.router import install_review_commands
    from app.modules.dispatch.router import install_manual_assignment
    factories=dict(router_factory=APIRouter,dependency=Depends,header_parameter=Header,
                   request_type=Request,response_factory=JSONResponse)
    install_review_commands(app,actor,engine,settings,**factories)
    install_manual_assignment(app,actor,engine,settings,**factories)
    from app.modules.dispatch.router import install_reassignment
    from app.modules.reviews.router import install_escalation
    install_reassignment(app,actor,engine,settings,**factories)
    install_escalation(app,actor,engine,settings,**factories)
    from app.modules.dispatch.router import install_report_reads
    install_report_reads(app,actor,engine,router_factory=APIRouter,dependency=Depends,query_parameter=Query)
    # Later P4 routers use the same current principal dependency.
    return router,actor,engine



