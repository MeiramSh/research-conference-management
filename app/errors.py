# Requirement 1.5, 1.6, 1.9, 1.10, 1.11, 3.2 - Global HTTP error mapping (409 for PostgreSQL SQLSTATE 23xxx integrity errors, 422 for domain rule violations).
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError


# Requirement 1.10, 1.11, 3.2 - Application-level domain validation error mapped to HTTP 422.
class DomainRuleError(Exception):
    def __init__(self, detail: str, status_code: int = 422) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code


# Requirement 3.2 - Register global FastAPI exception handlers for PostgreSQL integrity and domain rule errors.
def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(IntegrityError)
    async def integrity_error_handler(
        _request: Request, exc: IntegrityError
    ) -> JSONResponse:
        orig = getattr(exc, "orig", None)
        sqlstate = getattr(orig, "pgcode", None) or getattr(orig, "sqlstate", None)
        if sqlstate and str(sqlstate).startswith("23"):
            detail = str(orig).strip() or "Database integrity constraint violation."
            return JSONResponse(status_code=409, content={"detail": detail})
        detail = str(orig).strip() if orig else "Database integrity error."
        return JSONResponse(status_code=409, content={"detail": detail})

    @app.exception_handler(DomainRuleError)
    async def domain_rule_error_handler(
        _request: Request, exc: DomainRuleError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code, content={"detail": exc.detail}
        )
