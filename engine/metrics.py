"""Conversion metrics based on assigned users and deduplicated converters."""
from dataclasses import asdict, dataclass
from .assignment import AssignmentEngine
from .events import EventStore
from .experiment import Experiment


@dataclass(frozen=True)
class VariantMetrics:
    variant: str
    assigned_users: int
    conversions: int
    conversion_rate: float
    event_count: int

    def as_dict(self):
        return asdict(self)


class MetricsEngine:
    def __init__(self, assignments: AssignmentEngine, events: EventStore):
        self.assignments = assignments
        self.events = events

    def calculate(self, experiment: Experiment):
        users = self.assignments.assigned_users(experiment.experiment_id)
        events = self.events.list(experiment.experiment_id)
        output = {}
        for variant in (experiment.control, experiment.treatment):
            cohort = {user_id for user_id, assigned in users.items() if assigned == variant}
            variant_events = [e for e in events if e.user_id in cohort]
            converters = {e.user_id for e in variant_events if e.event_type == experiment.primary_metric}
            n = len(cohort)
            output[variant] = VariantMetrics(variant, n, len(converters), len(converters) / n if n else 0.0, len(variant_events))
        return output
