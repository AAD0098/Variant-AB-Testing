from fastapi.testclient import TestClient
from api.main import app, pipeline


def test_api_flow():
    client = TestClient(app)
    assert client.get("/health").json() == {"status": "ok"}
    payload = {"experiment_id": "api-test", "name": "CTA", "control": "old", "treatment": "new"}
    assert client.post("/experiments", json=payload).status_code == 201
    assert client.post("/experiments/api-test/status/running").status_code == 200
    assigned = client.post("/experiments/api-test/assign/user1")
    assert assigned.status_code == 200
    assert assigned.json()["variant"] in {"old", "new"}
    event = {"event_id": "click-1", "experiment_id": "api-test", "user_id": "user1", "event_type": "conversion"}
    assert client.post("/events", json=event).status_code == 201
    response = client.get("/experiments/api-test/report")
    assert response.status_code == 200
    assert sum(v["conversions"] for v in response.json()["metrics"].values()) == 1
    assert client.post("/experiments/api-test/assign/user1").json() == assigned.json()
    assert client.post("/experiments/api-test/status/completed").status_code == 200
    assert client.post("/experiments/api-test/assign/new_user").status_code == 400
