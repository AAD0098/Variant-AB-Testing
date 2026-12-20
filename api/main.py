"""FastAPI transport for local simulation and durable PostgreSQL deployment."""
from dataclasses import asdict
from functools import lru_cache
from math import isfinite
import hmac
import logging
import os

from fastapi import Depends, FastAPI, HTTPException, Request, Security
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, Response
from api.dashboard_v2 import HTML, CSS, JS
from api.brand_asset import LOGO_PNG
from api.google_brand_asset import GOOGLE_G_PNG
from api.import_csv import parse_csv
from engine.planning import sample_size
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field

from database.storage import SQLRepository
from engine.pipeline import Pipeline
from engine.events import Event

app = FastAPI(title="Variant Experimentation Platform", version="2.0.0",
              description="Experiment management, sticky assignment, event collection, and statistical analysis.")
pipeline = Pipeline()
logger = logging.getLogger(__name__)
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    if request.url.path.startswith("/api/v2/auth/"):
        # Validation diagnostics can otherwise reflect passwords and link tokens.
        detail = [{key: error[key] for key in ("loc", "msg", "type")} for error in exc.errors()]
        return JSONResponse({"detail": detail}, status_code=422)
    return await request_validation_exception_handler(request, exc)


class ExperimentIn(BaseModel):
    experiment_id: str = Field(min_length=1, max_length=200)
    name: str = Field(min_length=1, max_length=250)
    description: str = Field(default="", max_length=2000)
    control: str = Field(min_length=1, max_length=200)
    treatment: str = Field(min_length=1, max_length=200)
    primary_metric: str = Field(default="conversion", min_length=1, max_length=200)
    treatment_allocation: float = Field(default=0.5, gt=0, lt=1)


class EventIn(BaseModel):
    event_id: str = Field(min_length=1, max_length=200)
    experiment_id: str = Field(min_length=1, max_length=200)
    user_id: str = Field(min_length=1, max_length=200)
    event_type: str = Field(min_length=1, max_length=200)
    value: float = Field(default=1.0, ge=0, allow_inf_nan=False)


class CSVIn(BaseModel):
    csv: str = Field(min_length=1, max_length=180000)


class PlannerIn(BaseModel):
    baseline: float = Field(gt=0, lt=1, allow_inf_nan=False)
    mde: float = Field(gt=0, lt=1, allow_inf_nan=False)
    alpha: float = Field(default=.05, ge=.001, le=.2, allow_inf_nan=False)
    power: float = Field(default=.8, gt=.5, lt=.999, allow_inf_nan=False)
    allocation: float = Field(default=.5, ge=.05, le=.95, allow_inf_nan=False)


class MemoryRepository:
    """Only used for local legacy examples, never for an unconfigured Vercel deployment."""
    def create(self, **kwargs):
        return asdict(pipeline.create(**kwargs))

    def list_experiments(self):
        return [asdict(x) for x in pipeline.experiments.list()]

    def transition(self, exp_id, status):
        return asdict(pipeline.experiments.get(exp_id).transition(status))

    def assign(self, exp_id, user_id):
        exp = pipeline.experiments.get(exp_id)
        return {"experiment_id":exp_id,"user_id":user_id,"variant":pipeline.assignments.assign(user_id,exp)}

    def record_event(self, **item):
        pipeline.experiments.get(item["experiment_id"])
        existing = next((e for e in pipeline.events.list() if e.event_id == item["event_id"]), None)
        if existing:
            if any(getattr(existing,k) != v for k,v in item.items()):
                raise ValueError("event_id already exists with different data")
            return asdict(existing)
        return asdict(pipeline.events.record(Event(**item)))

    def report(self, exp_id, alpha=0.05):
        return pipeline.report(exp_id, alpha)

    def health(self):
        return {"status":"ok"}


@lru_cache(maxsize=4)
def _sql_repository(database_url, sqlite_path):
    return SQLRepository(database_url=database_url, sqlite_path=sqlite_path)


def current_repository():
    database_url = os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL")
    sqlite_path = os.getenv("AB_TEST_SQLITE_PATH")
    if database_url:
        return _sql_repository(database_url, None)
    if os.getenv("VERCEL") or os.getenv("AB_REQUIRE_POSTGRES") == "1":
        raise HTTPException(status_code=503, detail="PostgreSQL is not configured")
    if sqlite_path:
        return _sql_repository(None, sqlite_path)
    return MemoryRepository()


def authorize(key=Security(api_key_header)):
    expected = os.getenv("AB_API_KEY")
    if not expected:
        if os.getenv("VERCEL") or os.getenv("AB_REQUIRE_API_KEY") == "1":
            raise HTTPException(status_code=503, detail="API authorization is not configured")
        return
    if not key or not hmac.compare_digest(key.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="A valid X-API-Key is required")


def run(operation, *args, **kwargs):
    try:
        return operation(*args, **kwargs)
    except HTTPException:
        raise
    except KeyError as exc:
        raise HTTPException(status_code=404,detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400,detail=str(exc)) from exc
    except Exception as exc:
        # Never expose database connection strings or driver diagnostics to clients.
        logger.error("Storage operation failed: %s", type(exc).__name__)
        raise HTTPException(status_code=503,detail="Database operation failed") from exc


@app.get("/", include_in_schema=False)
def home():
    return HTMLResponse(HTML, headers={"Cache-Control":"no-store","Content-Security-Policy":
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
        "X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer"})


@app.get("/variant-logo.png", include_in_schema=False)
@app.get("/favicon.ico", include_in_schema=False)
def variant_logo():
    return Response(LOGO_PNG, media_type="image/png", headers={
        "Cache-Control":"public, max-age=86400", "X-Content-Type-Options":"nosniff"
    })


@app.get("/google-g.png", include_in_schema=False)
def google_signin_logo():
    return Response(GOOGLE_G_PNG, media_type="image/png", headers={
        "Cache-Control":"public, max-age=86400", "X-Content-Type-Options":"nosniff"
    })


@app.get("/dashboard.css", include_in_schema=False)
def dashboard_css():
    return Response(CSS, media_type="text/css", headers={"X-Content-Type-Options":"nosniff"})


@app.get("/dashboard.js", include_in_schema=False)
def dashboard_js():
    return Response(JS, media_type="application/javascript", headers={"X-Content-Type-Options":"nosniff"})


@app.get("/health")
def health(repository=Depends(current_repository)):
    return run(repository.health)


@app.get("/demo")
def demo(alpha: float = 0.05):
    """Read-only synthetic example; does not modify the live database."""
    if not isfinite(alpha) or not 0 < alpha < 1:
        raise HTTPException(status_code=400, detail="alpha must be between 0 and 1")
    demo_pipeline = Pipeline()
    exp = demo_pipeline.create(experiment_id="DEMO",name="Homepage CTA",description="Synthetic example",
                               control="original",treatment="new_cta")
    exp.transition("running")
    for i in range(1000):
        user = f"demo-{i}"
        variant = demo_pipeline.assignments.assign(user,exp)
        if (i*37)%100 < (14 if variant=="new_cta" else 10):
            demo_pipeline.events.record(Event(f"demo-{i}","DEMO",user,"conversion"))
    return {"synthetic":True, **demo_pipeline.report("DEMO", alpha)}


@app.post("/experiments", status_code=201, dependencies=[Depends(authorize)])
def create_experiment(item: ExperimentIn, repository=Depends(current_repository)):
    return run(repository.create, **item.model_dump())


@app.get("/experiments", dependencies=[Depends(authorize)])
def list_experiments(repository=Depends(current_repository)):
    return run(repository.list_experiments)


@app.post("/experiments/{experiment_id}/status/{status}", dependencies=[Depends(authorize)])
def transition(experiment_id: str, status: str, repository=Depends(current_repository)):
    return run(repository.transition, experiment_id,status)


@app.post("/experiments/{experiment_id}/assign/{user_id}", dependencies=[Depends(authorize)])
def assign(experiment_id: str, user_id: str, repository=Depends(current_repository)):
    return run(repository.assign,experiment_id,user_id)


@app.post("/events", status_code=201, dependencies=[Depends(authorize)])
def record_event(item: EventIn, repository=Depends(current_repository)):
    return run(repository.record_event, **item.model_dump())


@app.get("/experiments/{experiment_id}/report", dependencies=[Depends(authorize)])
def report(experiment_id: str, alpha: float = 0.05, repository=Depends(current_repository)):
    if not isfinite(alpha) or not 0 < alpha < 1:
        raise HTTPException(status_code=400,detail="alpha must be between 0 and 1")
    return run(repository.report,experiment_id,alpha)


@app.post("/experiments/{experiment_id}/import", dependencies=[Depends(authorize)])
def import_data(experiment_id: str, payload: CSVIn, repository=Depends(current_repository)):
    if not isinstance(repository, SQLRepository):
        raise HTTPException(status_code=409, detail="Configure PostgreSQL or local SQLite for CSV import")
    rows = run(parse_csv, payload.csv)
    return run(repository.import_rows, experiment_id, rows)


@app.post("/planner")
def planner(payload: PlannerIn):
    return run(sample_size, **payload.model_dump())


from api.v2 import router as variant_router
app.include_router(variant_router)

@app.middleware("http")
async def private_response_headers(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/v2"):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.get("/variant-sdk.mjs", include_in_schema=False)
def sdk_download():
    from api.sdk_asset import SDK
    return Response(SDK.lstrip("\n"),media_type="application/javascript",
                    headers={"Content-Disposition":"attachment; filename=variant-sdk.mjs",
                             "X-Content-Type-Options":"nosniff","Cache-Control":"public, max-age=300"})
