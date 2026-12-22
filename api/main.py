"""FastAPI composition root. Deployment entry point: api.main:app."""

from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from api.dependencies.legacy import pipeline, current_repository, authorize, MemoryRepository, _sql_repository
from api.schemas.experiments import ExperimentIn, EventIn, CSVIn, PlannerIn
from api.services.errors import run
from api.routes import web, legacy
from api.v2 import router as variant_router

app = FastAPI(title="Variant Experimentation Platform", version="2.0.0",
              description="Experiment management, sticky assignment, event collection, and statistical analysis.")


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    if request.url.path.startswith("/api/v2/auth/"):
        # Validation diagnostics can otherwise reflect passwords and link tokens.
        detail = [{key: error[key] for key in ("loc", "msg", "type")} for error in exc.errors()]
        return JSONResponse({"detail": detail}, status_code=422)
    return await request_validation_exception_handler(request, exc)

app.include_router(web.router)
app.include_router(legacy.router)
app.include_router(variant_router)


@app.middleware("http")
async def private_response_headers(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/v2"):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
    return response
