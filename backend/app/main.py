from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api.v1.routes import router
from app.config import validate_keys
from app.core.exceptions import Rejected

validate_keys()
app = FastAPI(title="PharmacyOS synthetic simulation", version="0.4")
app.include_router(router)


@app.exception_handler(Rejected)
async def reject(request, exc):
    return JSONResponse({"detail": exc.code}, status_code=exc.status)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse(
        {"detail": "invalid_input", "fields": [list(e["loc"]) for e in exc.errors()]},
        status_code=422,
    )


@app.exception_handler(SQLAlchemyError)
async def unavailable(request, exc):
    return JSONResponse({"detail": "database_failure_retry_same_key"}, status_code=503)
