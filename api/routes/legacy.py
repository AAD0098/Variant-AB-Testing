"""Legacy experiment API and the public synthetic demo."""

from math import isfinite
from fastapi import APIRouter, Depends, HTTPException

from api.dependencies.legacy import authorize, current_repository
from api.schemas.experiments import ExperimentIn, EventIn, CSVIn, PlannerIn
from api.services.errors import run
from api.services.import_csv import parse_csv
from database.storage import SQLRepository
from engine.events import Event
from engine.pipeline import Pipeline
from engine.planning import sample_size

router = APIRouter()


@router.get("/health")
def health(repository=Depends(current_repository)):
    return run(repository.health)


@router.get("/demo")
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


@router.post("/experiments", status_code=201, dependencies=[Depends(authorize)])
def create_experiment(item: ExperimentIn, repository=Depends(current_repository)):
    return run(repository.create, **item.model_dump())


@router.get("/experiments", dependencies=[Depends(authorize)])
def list_experiments(repository=Depends(current_repository)):
    return run(repository.list_experiments)


@router.post("/experiments/{experiment_id}/status/{status}", dependencies=[Depends(authorize)])
def transition(experiment_id: str, status: str, repository=Depends(current_repository)):
    return run(repository.transition, experiment_id,status)


@router.post("/experiments/{experiment_id}/assign/{user_id}", dependencies=[Depends(authorize)])
def assign(experiment_id: str, user_id: str, repository=Depends(current_repository)):
    return run(repository.assign,experiment_id,user_id)


@router.post("/events", status_code=201, dependencies=[Depends(authorize)])
def record_event(item: EventIn, repository=Depends(current_repository)):
    return run(repository.record_event, **item.model_dump())


@router.get("/experiments/{experiment_id}/report", dependencies=[Depends(authorize)])
def report(experiment_id: str, alpha: float = 0.05, repository=Depends(current_repository)):
    if not isfinite(alpha) or not 0 < alpha < 1:
        raise HTTPException(status_code=400,detail="alpha must be between 0 and 1")
    return run(repository.report,experiment_id,alpha)


@router.post("/experiments/{experiment_id}/import", dependencies=[Depends(authorize)])
def import_data(experiment_id: str, payload: CSVIn, repository=Depends(current_repository)):
    if not isinstance(repository, SQLRepository):
        raise HTTPException(status_code=409, detail="Configure PostgreSQL or local SQLite for CSV import")
    rows = run(parse_csv, payload.csv)
    return run(repository.import_rows, experiment_id, rows)


@router.post("/planner")
def planner(payload: PlannerIn):
    return run(sample_size, **payload.model_dump())
