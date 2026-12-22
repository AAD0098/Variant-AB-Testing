"""Exercise a fresh Compose stack, then verify its data after container recreation."""

import argparse
import json
from http.cookiejar import CookieJar
from urllib.request import HTTPCookieProcessor, Request, build_opener


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("seed", "verify"))
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    client = build_opener(HTTPCookieProcessor(CookieJar()))
    headers = {"X-Variant-Request": "1", "Content-Type": "application/json"}

    def request(path, *, method="GET", payload=None):
        data = None if payload is None else json.dumps(payload).encode()
        req = Request(args.base_url + path, data=data, headers=headers, method=method)
        with client.open(req, timeout=10) as response:
            return json.load(response)

    for path in ("/health", "/api/v2/health"):
        health = request(path)
        assert health["storage"] == "postgresql" and health["schema_ready"], health

    credentials = {"email": "compose-smoke@example.test", "password": "compose-smoke-local-test"}
    if args.phase == "seed":
        request("/api/v2/auth/signup", method="POST", payload={"name": "Compose smoke test", **credentials})
    else:
        request("/api/v2/auth/login", method="POST", payload=credentials)

    headers["X-Workspace-ID"] = request("/api/v2/me")["workspaces"][0]["id"]
    experiments = "/api/v2/experiments"
    experiment = experiments + "/compose-smoke"

    if args.phase == "seed":
        request(experiments, method="POST", payload={
            "experiment_id": "compose-smoke",
            "name": "Compose smoke test",
            "control": "control",
            "treatment": "treatment",
        })
        request(experiment + "/status/running", method="POST")
        request(experiment + "/import", method="POST", payload={
            "csv": "user_id,event_id,event_type,value\nvisitor-1,event-1,conversion,1\nvisitor-2,,,\n",
        })

    report = request(experiment + "/report")
    cohorts = report["metrics"].values()
    assert sum(row["assigned_users"] for row in cohorts) == 2, report
    assert sum(row["conversions"] for row in cohorts) == 1, report
    print(f"Compose {args.phase}: PostgreSQL report contains 2 participants and 1 conversion.")


if __name__ == "__main__":
    main()
