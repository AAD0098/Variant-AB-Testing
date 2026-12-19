"""In-memory application service wiring all components together."""
from .experiment import Experiment, ExperimentRegistry
from .assignment import AssignmentEngine
from .events import Event, EventStore
from .metrics import MetricsEngine
from .decision import decide
from .planning import enrich_report


class Pipeline:
    def __init__(self):
        self.experiments = ExperimentRegistry()
        self.assignments = AssignmentEngine()
        self.events = EventStore(self.assignments)
        self.metrics = MetricsEngine(self.assignments, self.events)

    def create(self, **kwargs):
        return self.experiments.create(Experiment(**kwargs))

    def report(self, experiment_id: str, alpha: float = 0.05):
        exp = self.experiments.get(experiment_id)
        metrics = self.metrics.calculate(exp)
        return enrich_report({"experiment_id": experiment_id, "status": exp.status.value,
                "metrics": {key: value.as_dict() for key, value in metrics.items()},
                "decision": decide(metrics[exp.control], metrics[exp.treatment], alpha)}, exp.control, exp.treatment, exp.treatment_allocation)
