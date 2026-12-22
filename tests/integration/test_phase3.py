"""Phase 3 tests: authorization, transactional import, report quality, planner, UI assets."""
import os
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from api.main import app
from api.services.import_csv import parse_csv
from engine.planning import ratio_check, sample_size, enrich_report


def test_csv_accepts_utf8_bom_and_windows_line_endings():
    plain = "user_id,event_id,event_type,value\nu1,e1,conversion,2.5\nu2,,,\n"
    windows = "\ufeff" + plain.replace("\n", "\r\n")

    assert parse_csv(windows) == parse_csv(plain) == [
        {"user_id": "u1", "event_id": "e1", "event_type": "conversion", "value": 2.5},
        {"user_id": "u2", "event_id": "", "event_type": "", "value": 1.0},
    ]


class SampleSizeTests(unittest.TestCase):
    def test_quarter_treatment_allocation(self):
        plan = sample_size(baseline=0.10, mde=0.02, allocation=0.25)
        self.assertGreater(plan["control"], 0)
        self.assertGreater(plan["treatment"], 0)
        self.assertEqual(plan["control"] + plan["treatment"], plan["total"])
        self.assertAlmostEqual(plan["treatment"], plan["total"] * 0.25, delta=1)

    def test_allocation_below_five_percent(self):
        with self.assertRaises(ValueError):
            sample_size(baseline=0.10, mde=0.02, allocation=0.049)


class PhaseThreeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.env = patch.dict(os.environ, {"AB_TEST_SQLITE_PATH":str(Path(self.tmp.name)/"phase3.sqlite3"),
                                           "AB_API_KEY":"test-only"},clear=True)
        self.env.start()
        self.client = TestClient(app)
        self.headers = {"X-API-Key":"test-only"}
        self.payload = {"experiment_id":"phase3","name":"Experiment","control":"A","treatment":"B"}
        self.assertEqual(self.client.post("/experiments",json=self.payload,headers=self.headers).status_code,201)
        self.assertEqual(self.client.post("/experiments/phase3/status/running",headers=self.headers).status_code,200)

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def report(self):
        return self.client.get("/experiments/phase3/report",headers=self.headers).json()

    def test_dashboard_and_demo(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code,200)
        self.assertIn("Experiment overview",response.text)
        self.assertIn("script-src 'self'",response.headers["content-security-policy"])
        self.assertEqual(self.client.get("/dashboard.js").status_code,200)
        self.assertEqual(self.client.get("/dashboard.css").status_code,200)
        demo = self.client.get("/demo?alpha=.01").json()
        self.assertTrue(demo["synthetic"])
        self.assertEqual(demo["decision"]["analysis"]["alpha"],.01)
        self.assertEqual(demo["quality"]["status"],"pass")

    def test_secure_atomic_import_and_retry(self):
        path="/experiments/phase3/import"
        payload={"csv":"user_id,event_id,event_type,value\nu1,e1,conversion,1\nu2,,,\n"}
        self.assertEqual(self.client.post(path,json=payload).status_code,401)
        r=self.client.post(path,json=payload,headers=self.headers)
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json(),{"rows":2,"assigned":2,"events":1,"duplicates":0})
        self.assertEqual(self.client.post(path,json=payload,headers=self.headers).json()["duplicates"],1)
        conflict={"csv":"user_id,event_id,event_type\nu3,e3,conversion\nu4,e1,conversion\n"}
        self.assertEqual(self.client.post(path,json=conflict,headers=self.headers).status_code,400)
        report=self.report()
        self.assertEqual(sum(v["assigned_users"] for v in report["metrics"].values()),2)
        self.assertEqual(sum(v["conversions"] for v in report["metrics"].values()),1)
        self.client.post("/experiments/phase3/status/completed",headers=self.headers)
        self.assertEqual(self.client.post(path,json=payload,headers=self.headers).status_code,400)

    def test_csv_validation(self):
        for data in ["user_id,event_id,event_type\na,e,\n",
                     "user_id,event_id,event_type,value\na,e,conversion,nan\n",
                     "user_id,event_id,event_type\na,e,conversion,extra\n",
                     "user_id,event_id,event_type\n"+("a,,\n"*501)]:
            with self.assertRaises(ValueError):
                parse_csv(data)

    def test_planner(self):
        r=self.client.post("/planner",json={"baseline":.1,"mde":.02})
        self.assertEqual(r.status_code,200)
        result=r.json()
        self.assertEqual(result["control"],result["treatment"])
        self.assertGreater(result["total"],7000)
        self.assertLess(result["total"],8500)
        self.assertGreater(sample_size(.1,.01)["total"],result["total"])
        self.assertEqual(self.client.post("/planner",json={"baseline":.99,"mde":.1}).status_code,400)

    def test_quality_guard(self):
        self.assertEqual(ratio_check(0,0,.5)["status"],"insufficient_data")
        self.assertEqual(ratio_check(50,50,.5)["status"],"pass")
        self.assertEqual(ratio_check(95,5,.5)["status"],"mismatch")
        r={"metrics":{"A":{"assigned_users":95},"B":{"assigned_users":5}},"decision":{"verdict":"treatment_wins"}}
        self.assertEqual(enrich_report(r,"A","B",.5)["decision"]["verdict"],"investigate_allocation")


if __name__=="__main__":
    unittest.main()
