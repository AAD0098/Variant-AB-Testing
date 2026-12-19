"""Validated experiment specifications and lifecycle management."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict


class ExperimentStatus(str, Enum):
    DRAFT = "draft"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"


@dataclass
class Experiment:
    experiment_id: str
    name: str
    description: str
    control: str
    treatment: str
    primary_metric: str = "conversion"
    status: ExperimentStatus = ExperimentStatus.DRAFT
    treatment_allocation: float = 0.5
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self):
        for key in ("experiment_id", "name", "control", "treatment", "primary_metric"):
            if not isinstance(getattr(self, key), str) or not getattr(self, key).strip():
                raise ValueError(f"{key} must be a nonempty string")
        if self.control == self.treatment:
            raise ValueError("control and treatment must differ")
        if not isinstance(self.treatment_allocation, (int, float)) or not 0 < self.treatment_allocation < 1:
            raise ValueError("treatment_allocation must be between 0 and 1")
        self.status = ExperimentStatus(self.status)

    def transition(self, next_status: str):
        target = ExperimentStatus(next_status)
        allowed = {
            ExperimentStatus.DRAFT: {ExperimentStatus.RUNNING},
            ExperimentStatus.RUNNING: {ExperimentStatus.PAUSED, ExperimentStatus.COMPLETED},
            ExperimentStatus.PAUSED: {ExperimentStatus.RUNNING, ExperimentStatus.COMPLETED},
            ExperimentStatus.COMPLETED: set(),
        }
        if target not in allowed[self.status]:
            raise ValueError(f"invalid transition: {self.status.value} to {target.value}")
        self.status = target
        return self


class ExperimentRegistry:
    def __init__(self):
        self._experiments: Dict[str, Experiment] = {}

    def create(self, exp: Experiment) -> Experiment:
        if exp.experiment_id in self._experiments:
            raise ValueError("experiment ID already exists")
        self._experiments[exp.experiment_id] = exp
        return exp

    def get(self, experiment_id: str) -> Experiment:
        if experiment_id not in self._experiments:
            raise KeyError(f"unknown experiment: {experiment_id}")
        return self._experiments[experiment_id]

    def list(self):
        return list(self._experiments.values())
