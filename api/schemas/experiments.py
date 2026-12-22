"""Experiment, event, CSV and planner request models."""

from pydantic import BaseModel, Field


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


class Assignment(BaseModel):
    experiment_id: str=Field(min_length=1,max_length=96)
    user_id: str=Field(min_length=1,max_length=200)
