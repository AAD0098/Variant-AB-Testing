"""Stable, salted user bucketing per experiment."""
import hashlib
from .experiment import Experiment, ExperimentStatus


class AssignmentEngine:
    def __init__(self):
        self._assignments = {}

    @staticmethod
    def bucket(user_id: str, experiment_id: str) -> float:
        if not user_id or not experiment_id:
            raise ValueError("user ID and experiment ID are required")
        payload = f"{len(experiment_id)}:{experiment_id}:{len(user_id)}:{user_id}".encode()
        digest = hashlib.sha256(payload).digest()
        return int.from_bytes(digest[:8], "big") / 2**64

    def assign(self, user_id: str, experiment: Experiment) -> str:
        key = (experiment.experiment_id, user_id)
        if key in self._assignments:
            return self._assignments[key]
        if experiment.status != ExperimentStatus.RUNNING:
            raise ValueError("experiment must be running to assign new users")
        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("user ID must be nonempty")
        variant = experiment.treatment if self.bucket(user_id, experiment.experiment_id) < experiment.treatment_allocation else experiment.control
        self._assignments[key] = variant
        return variant

    def get(self, experiment_id: str, user_id: str):
        return self._assignments.get((experiment_id, user_id))

    def counts(self, experiment_id: str, experiment: Experiment):
        result = {experiment.control: 0, experiment.treatment: 0}
        for (exp_id, _), variant in self._assignments.items():
            if exp_id == experiment_id:
                result[variant] += 1
        return result

    def assigned_users(self, experiment_id: str):
        return {user_id: variant for (exp_id, user_id), variant in self._assignments.items() if exp_id == experiment_id}
