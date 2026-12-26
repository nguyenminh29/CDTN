"""FastAPI entrypoint. Run one API process; no model or worker starts here."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.platform.config import Settings
from app.platform.database import Database
from app.api.routes import install_api


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    database = Database(settings.db_config_path)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        try:
            yield
        finally:
            database.close()

    app = FastAPI(title="IT Helpdesk", version="0.4.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware, allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PUT", "PATCH"], allow_headers=["Accept", "Content-Type", "Authorization", "Idempotency-Key"],
    )

    @app.get("/health/live", tags=["health"])
    def live():
        return {"status": "ok", "service": "helpdesk-api"}

    @app.get("/health/ready", tags=["health"], responses={503: {"description": "Database unavailable"}})
    def ready():
        db_status = database.status()
        # This readiness scope never claims that the worker/model pipeline is running.
        policy_status='not_implemented'
        if db_status=='up':
            try:
                from sqlalchemy import select,func
                from app.models import policies
                with database.engine.connect() as c:
                    policy_status='up' if c.execute(select(func.count()).select_from(policies).where(policies.c.status=='ACTIVE')).scalar_one()==1 else 'not_initialized'
            except Exception: policy_status='not_initialized'
        return JSONResponse(status_code=200 if db_status == "up" else 503, content={
            "status": "ok" if db_status == "up" else "unavailable",
            "scope": "api_database",
            "components": {"api": "up", "database": db_status,
                           "worker": "not_implemented", "model": "not_implemented",
                           "policy": policy_status},
        })

    install_api(app, database, settings)
    return app


