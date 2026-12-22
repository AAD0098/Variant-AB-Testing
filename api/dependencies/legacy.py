"""Legacy API key authorization and local/durable repository selection."""

from dataclasses import asdict
from functools import lru_cache
import hmac
import os

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

from database.storage import SQLRepository
from engine.events import Event
from engine.pipeline import Pipeline

pipeline = Pipeline()
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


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
