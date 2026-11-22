"""Consistent JSON error handling.

Design decision: every error the API returns has the same shape:

    {"error": {"code": "LOCATION_NOT_FOUND", "message": "...", "details": {...}}}

The frontend can therefore show `error.message` to the user and switch on
`error.code` for special cases, without guessing at different formats.
"""
import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

log = logging.getLogger(__name__)


class AppError(Exception):
    """Base class for errors we raise on purpose. Carries an HTTP status."""

    status_code = 400
    code = "BAD_REQUEST"

    def __init__(self, message: str, *, details: Any = None, status_code: int | None = None, code: str | None = None):
        super().__init__(message)
        self.message = message
        self.details = details
        if status_code is not None:
            self.status_code = status_code
        if code is not None:
            self.code = code


class LocationNotFoundError(AppError):
    status_code = 404
    code = "LOCATION_NOT_FOUND"


class InvalidDateRangeError(AppError):
    status_code = 422
    code = "INVALID_DATE_RANGE"


class RecordNotFoundError(AppError):
    status_code = 404
    code = "RECORD_NOT_FOUND"


class UpstreamError(AppError):
    """A third-party API (Open-Meteo, Nominatim, YouTube) failed."""

    status_code = 502
    code = "UPSTREAM_ERROR"


class UpstreamTimeoutError(UpstreamError):
    status_code = 504
    code = "UPSTREAM_TIMEOUT"


def error_body(code: str, message: str, details: Any = None) -> dict:
    return {"error": {"code": code, "message": message, "details": details}}


def _friendly_validation_message(errors: list[dict]) -> str:
    """Turn Pydantic's error list into one readable sentence."""
    parts = []
    for err in errors:
        loc = [str(p) for p in err.get("loc", []) if p not in ("body", "query", "path")]
        field = ".".join(loc)
        msg = err.get("msg", "Invalid value").removeprefix("Value error, ")
        parts.append(f"{field}: {msg}" if field else msg)
    return "; ".join(parts) or "Invalid request."


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError):
        return JSONResponse(status_code=exc.status_code, content=error_body(exc.code, exc.message, exc.details))

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, exc: RequestValidationError):
        errors = exc.errors()
        # Date-range problems get their own code so the UI can highlight the date fields.
        is_date = any("date" in ".".join(map(str, e.get("loc", []))) or "date" in e.get("msg", "").lower() for e in errors)
        code = "INVALID_DATE_RANGE" if is_date else "VALIDATION_ERROR"
        clean = [{"loc": e.get("loc"), "msg": e.get("msg"), "type": e.get("type")} for e in errors]
        return JSONResponse(status_code=422, content=error_body(code, _friendly_validation_message(errors), clean))

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(_: Request, exc: StarletteHTTPException):
        code = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}.get(exc.status_code, "HTTP_ERROR")
        return JSONResponse(status_code=exc.status_code, content=error_body(code, str(exc.detail)))

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, exc: Exception):
        log.exception("Unhandled error: %s", exc)
        return JSONResponse(status_code=500, content=error_body("INTERNAL_ERROR", "Something went wrong on our side. Please try again."))
