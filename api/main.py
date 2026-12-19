"""FastAPI transport for phases 1 and 2."""
from dataclasses import asdict
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from engine.pipeline import Pipeline
from engine.events import Event

app = FastAPI(title="A/B Testing Pipeline", version="0.2.0")
pipeline = Pipeline()  # In-memory only. Restart resets experiments and events.


class ExperimentIn(BaseModel):
    experiment_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    description: str = ""
    control: str = Field(min_length=1)
    treatment: str = Field(min_length=1)
    primary_metric: str = "conversion"
    treatment_allocation: float = Field(default=0.5, gt=0, lt=1)


class EventIn(BaseModel):
    event_id: str
    experiment_id: str
    user_id: str
    event_type: str
    value: float = Field(default=1.0, ge=0)


def raise_validation_error(exc):
    if isinstance(exc, KeyError):
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/experiments", status_code=201)
def create_experiment(item: ExperimentIn):
    try:
        return asdict(pipeline.create(**item.model_dump()))
    except ValueError as exc:
        raise_validation_error(exc)


@app.get("/experiments")
def list_experiments():
    return [asdict(x) for x in pipeline.experiments.list()]


@app.post("/experiments/{experiment_id}/status/{status}")
def transition(experiment_id: str, status: str):
    try:
        return asdict(pipeline.experiments.get(experiment_id).transition(status))
    except (ValueError, KeyError) as exc:
        raise_validation_error(exc)


@app.post("/experiments/{experiment_id}/assign/{user_id}")
def assign(experiment_id: str, user_id: str):
    try:
        exp = pipeline.experiments.get(experiment_id)
        return {"experiment_id": experiment_id, "user_id": user_id, "variant": pipeline.assignments.assign(user_id, exp)}
    except (ValueError, KeyError) as exc:
        raise_validation_error(exc)


@app.post("/events", status_code=201)
def record_event(item: EventIn):
    try:
        pipeline.experiments.get(item.experiment_id)
        event = pipeline.events.record(Event(**item.model_dump()))
        return asdict(event)
    except (ValueError, KeyError) as exc:
        raise_validation_error(exc)


@app.get("/experiments/{experiment_id}/report")
def report(experiment_id: str, alpha: float = 0.05):
    try:
        return pipeline.report(experiment_id, alpha)
    except (ValueError, KeyError) as exc:
        raise_validation_error(exc)
