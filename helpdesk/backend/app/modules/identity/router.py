"""Administration HTTP adapters; five roles remain fixed by the permission matrix."""
from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import JSONResponse

from app.core.auth import PERMISSIONS, principal, require
from app.modules.identity import administration as service
from app.modules.identity.schemas import StateCommand, UserCreate, UserUpdate


def install_administration(app, actor, engine, settings):
    r = APIRouter(prefix='/api/v1/admin')

    @r.get('/roles')
    def roles(p=Depends(actor)):
        with engine().connect() as c:
            require(principal(c, p.id), 'user.manage')
            return {'items': [{'code': code} for code in sorted(PERMISSIONS)]}

    @r.get('/users')
    def users(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), p=Depends(actor)):
        return service.read_users(engine(), p.id, page, page_size)

    @r.get('/users/{uid}')
    def user(uid: int, p=Depends(actor)):
        return service.read_user(engine(), p.id, uid)

    def run(uid, action, payload, request, p, key):
        status, body = service.command(engine(), settings, p.id, uid, action, payload, key, request.state.correlation_id)
        return JSONResponse(status_code=status, content=body)

    @r.post('/users')
    def create(payload: UserCreate, request: Request, p=Depends(actor), key: str = Header(alias='Idempotency-Key')):
        return run(None, 'create', payload, request, p, key)

    @r.put('/users/{uid}')
    def update(uid: int, payload: UserUpdate, request: Request, p=Depends(actor), key: str = Header(alias='Idempotency-Key')):
        return run(uid, 'update', payload, request, p, key)

    @r.post('/users/{uid}/deactivate')
    def deactivate(uid: int, payload: StateCommand, request: Request, p=Depends(actor), key: str = Header(alias='Idempotency-Key')):
        return run(uid, 'deactivate', payload, request, p, key)

    app.include_router(r)
