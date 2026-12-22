"""Idempotent event collection with assignment verification."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
from .assignment import AssignmentEngine


@dataclass(frozen=True)
class Event:
    event_id: str
    experiment_id: str
    user_id: str
    event_type: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    value: float = 1.0

    def __post_init__(self):
        for key in ("event_id", "experiment_id", "user_id", "event_type"):
            if not getattr(self, key) or not str(getattr(self, key)).strip():
                raise ValueError(f"{key} is required")
        if self.value < 0:
            raise ValueError("event value cannot be negative")


class EventStore:
    def __init__(self, assignments: AssignmentEngine):
        self.assignments = assignments
        self._events = {}

    def record(self, event: Event) -> Event:
        if event.event_id in self._events:
            existing = self._events[event.event_id]
            # A retry builds a new Event, so its timestamp differs; compare
            # the fields the caller supplied, as the SQL repository does.
            if (event.experiment_id, event.user_id, event.event_type, event.value) == \
                    (existing.experiment_id, existing.user_id, existing.event_type, existing.value):
                return existing
            raise ValueError("event_id already exists with different data")
        if self.assignments.get(event.experiment_id, event.user_id) is None:
            raise ValueError("user must be assigned before an event can be recorded")
        self._events[event.event_id] = event
        return event

    def list(self, experiment_id: Optional[str] = None):
        values = list(self._events.values())
        return [e for e in values if e.experiment_id == experiment_id] if experiment_id else values
