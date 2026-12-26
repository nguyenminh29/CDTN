"""HTTP error envelopes for existing application failures."""
from zoneinfo import ZoneInfoNotFoundError

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.shared.errors import DomainError


def install_error_handlers(app: FastAPI) -> None:
    """Register the four existing handlers without changing their envelopes."""

    @app.exception_handler(DomainError)
    async def domain_error(request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(status_code=exc.status, content={"error": {
            "code": exc.code,
            "message": exc.message,
            "reasons": list(exc.reasons),
            "correlation_id": request.state.correlation_id,
        }})

    @app.exception_handler(RequestValidationError)
    async def invalid_request(
        request: Request, exc: RequestValidationError,
    ) -> JSONResponse:
        return JSONResponse(status_code=422, content={"error": {
            "code": "INVALID_PAYLOAD",
            "message": "Dữ liệu không hợp lệ.",
            "reasons": [],
            "correlation_id": request.state.correlation_id,
        }})

    @app.exception_handler(ZoneInfoNotFoundError)
    async def invalid_timezone(
        request: Request, exc: ZoneInfoNotFoundError,
    ) -> JSONResponse:
        return JSONResponse(status_code=422, content={"error": {
            "code": "INVALID_TIMEZONE",
            "message": "Múi giờ không hợp lệ.",
            "reasons": [],
            "correlation_id": request.state.correlation_id,
        }})

    @app.exception_handler(SQLAlchemyError)
    async def unavailable(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        return JSONResponse(status_code=503, content={"error": {
            "code": "DATABASE_OPERATION_FAILED",
            "message": "Không thể hoàn tất thao tác dữ liệu.",
            "reasons": [],
            "correlation_id": request.state.correlation_id,
        }})
