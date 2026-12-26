"""HTTP policy routes using the existing authorization and command protocol."""
from collections.abc import Callable
from typing import Any

from fastapi import APIRouter, Depends, FastAPI, Header, Request
from fastapi.responses import JSONResponse
from sqlalchemy.engine import Engine

from app.core.auth import require
from app.platform.config import Settings
from app.schemas.http import Activate, PolicyCreate
from app.services.commands import execute

from .service import activate_policy, create_policy, list_policies


def install_policies(
    app: FastAPI, actor: Callable[..., Any], engine: Callable[[], Engine],
    settings: Settings, serialize: Callable[[Any], Any],
) -> None:
    r = APIRouter(prefix="/api/v1")

    def result(value: tuple[int, dict[str, Any]]) -> JSONResponse:
        return JSONResponse(status_code=value[0], content=value[1])

    @r.get("/policies")
    def read_policies(p=Depends(actor)):
        require(p, "policy.read")
        with engine().connect() as c:
            return serialize({"items": list_policies(c)})

    @r.post("/policies")
    def add_policy(
        payload: PolicyCreate, request: Request, p=Depends(actor),
        key: str = Header(alias="Idempotency-Key"),
    ):
        return result(execute(
            engine(), settings, p.id, "policies:create", key,
            payload.model_dump(mode="json"),
            lambda c, current: require(current, "policy.manage"),
            lambda c, current, _: create_policy(
                c, current, payload, request.state.correlation_id,
            ),
        ))

    @r.post("/policies/{pid}/activate")
    def activate(
        pid: int, payload: Activate, request: Request, p=Depends(actor),
        key: str = Header(alias="Idempotency-Key"),
    ):
        return result(execute(
            engine(), settings, p.id, f"policies:{pid}:activate", key,
            payload.model_dump(mode="json"),
            lambda c, current: require(current, "policy.manage"),
            lambda c, current, _: activate_policy(
                c, current, pid, payload, request.state.correlation_id,
            ),
        ))

    app.include_router(r)
