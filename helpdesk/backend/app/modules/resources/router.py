"""Configuration routes use management permissions, without workload expansion."""
from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import JSONResponse

from app.modules.identity.schemas import StateCommand
from app.modules.resources import administration as service
from app.modules.resources.schemas import CatalogCreate, CatalogUpdate
from app.services.resources import resource_json


def install_administration(app, actor, engine, settings):
    r = APIRouter(prefix='/api/v1/admin')

    @r.get('/technicians')
    def configuration(p=Depends(actor)):
        return resource_json(service.read_configuration(engine(), p.id))

    # Install separate closures to retain validated DTOs in OpenAPI.
    def install_catalog(kind):
        catalog = APIRouter(prefix='/' + kind)

        @catalog.get('')
        def listing(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), p=Depends(actor)):
            return service.read_catalog(engine(), p.id, kind, page, page_size)

        def run(selected, action, payload, request, p, key):
            status, body = service.command(engine(), settings, p.id, kind, selected, action, payload, key, request.state.correlation_id)
            return JSONResponse(status_code=status, content=body)

        @catalog.post('')
        def create(payload: CatalogCreate, request: Request, p=Depends(actor), key: str = Header(alias='Idempotency-Key')):
            return run(None, 'create', payload, request, p, key)

        @catalog.put('/{identifier}')
        def update(identifier: int, payload: CatalogUpdate, request: Request, p=Depends(actor), key: str = Header(alias='Idempotency-Key')):
            return run(identifier, 'update', payload, request, p, key)

        @catalog.post('/{identifier}/deactivate')
        def deactivate(identifier: int, payload: StateCommand, request: Request, p=Depends(actor), key: str = Header(alias='Idempotency-Key')):
            return run(identifier, 'deactivate', payload, request, p, key)

        r.include_router(catalog)

    for kind in ('categories', 'skills'):
        install_catalog(kind)
    app.include_router(r)
