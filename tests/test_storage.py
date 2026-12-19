"""Exercise the real repository logic with a temporary SQLite database.
Set TEST_DATABASE_URL to a dedicated empty PostgreSQL database to exercise Postgres
with a unique experiment id instead.
"""
import os
import uuid
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from fastapi.testclient import TestClient
from unittest.mock import patch

from api.main import app
from database.storage import SQLRepository


class PersistentRepositoryTests(unittest.TestCase):
    def test_end_to_end_persistence_and_idempotency(self):
        with TemporaryDirectory() as tmp:
            url = os.getenv("TEST_DATABASE_URL")
            kwargs = {"database_url":url} if url else {"sqlite_path":str(Path(tmp)/"test.sqlite3")}
            first = SQLRepository(**kwargs)
            exp_id = f"test-{uuid.uuid4().hex}"
            first.create(experiment_id=exp_id,name="CTA",description="test",control="A",treatment="B")
            with self.assertRaises(ValueError):
                first.assign(exp_id,"user")
            first.transition(exp_id,"running")
            users = [f"test-{i}" for i in range(100)]
            for user in users:
                first.assign(exp_id,user)
            event = {"event_id":f"{exp_id}-event","experiment_id":exp_id,"user_id":users[0],"event_type":"conversion","value":1.0}
            original = first.record_event(**event)
            # New SQLRepository simulates a new application process.
            second = SQLRepository(**kwargs)
            self.assertEqual(first.assign(exp_id,users[0]),second.assign(exp_id,users[0]))
            self.assertEqual(original,second.record_event(**event))
            with self.assertRaises(ValueError):
                second.record_event(**{**event,"event_type":"other"})
            with self.assertRaises(ValueError):
                second.record_event(**{**event,"event_id":exp_id+"-unknown","user_id":"missing"})
            report = second.report(exp_id)
            self.assertEqual(sum(x["assigned_users"] for x in report["metrics"].values()),100)
            self.assertEqual(sum(x["conversions"] for x in report["metrics"].values()),1)
            self.assertEqual(sum(x["event_count"] for x in report["metrics"].values()),1)
            second.transition(exp_id,"completed")
            with self.assertRaises(ValueError):
                first.assign(exp_id,"new")
            self.assertEqual(second.health()["status"],"ok")

    def test_api_with_persistence_and_authorization(self):
        with TemporaryDirectory() as tmp:
            env = {"AB_TEST_SQLITE_PATH":str(Path(tmp)/"api.sqlite3"),"AB_API_KEY":"temporary-test-key"}
            with patch.dict(os.environ,env,clear=True):
                c = TestClient(app)
                self.assertEqual(c.get("/health").json()["storage"],"sqlite")
                self.assertEqual(c.get("/experiments").status_code,401)
                h = {"X-API-Key":"temporary-test-key"}
                payload = {"experiment_id":"API","name":"CTA","control":"A","treatment":"B"}
                self.assertEqual(c.post("/experiments",json=payload,headers=h).status_code,201)
                self.assertEqual(c.post("/experiments/API/status/running",headers=h).status_code,200)
                self.assertEqual(c.post("/experiments/API/assign/user",headers=h).status_code,200)
                event = {"event_id":"EV","experiment_id":"API","user_id":"user","event_type":"conversion"}
                self.assertEqual(c.post("/events",json=event,headers=h).status_code,201)
                self.assertEqual(c.post("/events",json=event,headers=h).status_code,201)
                r=c.get("/experiments/API/report",headers=h)
                self.assertEqual(r.status_code,200)
                self.assertEqual(sum(x["conversions"] for x in r.json()["metrics"].values()),1)
                self.assertEqual(c.get("/demo").json()["synthetic"],True)

    def test_vercel_does_not_fall_back_to_memory(self):
        with patch.dict(os.environ,{"VERCEL":"1"},clear=True):
            c=TestClient(app)
            self.assertEqual(c.get("/health").status_code,503)
            self.assertEqual(c.get("/experiments").status_code,503)


if __name__ == "__main__":
    unittest.main()
