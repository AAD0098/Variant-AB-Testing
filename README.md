# A/B Testing Pipeline — Phases 1 and 2

Based on the architecture in [Data-Wizards-2026/AB-testing-Pipeline](https://github.com/Data-Wizards-2026/AB-testing-Pipeline). This is an independent implementation and **not** an official release of the original project.

## Scope

**Phase 1: Experiment management and assignment** — experiment validation, lifecycle (`draft → running ↔ paused → completed`), deterministic SHA-256 bucketing, repeat-visit sticky assignment, configurable control/treatment split, and experiment isolation.

**Phase 2: Collection and analysis** — idempotent event ingestion, assignment validation, unique-user conversion rates, relative/absolute lift, two-sided pooled two-proportion z-test, approximate confidence interval, statistical warnings and decision recommendations. FastAPI endpoints and pytest coverage provide a runnable demonstration.

> **Important:** This is a single-process, in-memory teaching/reference implementation. Data resets whenever the process restarts. It is not yet suitable for production or multi-worker deployment. The normal-approximation test assumes independent users and a fixed analysis horizon; do not interpret repeated dashboard peeks as valid fixed-horizon significance. No multiple-testing correction, persistence, authentication, SRM check, or sequential testing is implemented.

## Setup

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python -m pytest -q
python main.py
uvicorn api.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for the interactive API.

## Quick API demo

```bash
curl -X POST http://127.0.0.1:8000/experiments -H 'Content-Type: application/json' -d '{"experiment_id":"EXP001","name":"CTA test","control":"original","treatment":"redesign","primary_metric":"conversion"}'
curl -X POST http://127.0.0.1:8000/experiments/EXP001/status/running
curl -X POST http://127.0.0.1:8000/experiments/EXP001/assign/user-101
curl -X POST http://127.0.0.1:8000/events -H 'Content-Type: application/json' -d '{"event_id":"evt-101","experiment_id":"EXP001","user_id":"user-101","event_type":"conversion"}'
curl http://127.0.0.1:8000/experiments/EXP001/report
```

## Layout

- `engine/experiment.py` — experiment definitions and lifecycle
- `engine/assignment.py` — deterministic assignment
- `engine/events.py` — ingestion and deduplication
- `engine/metrics.py` — conversion metrics
- `engine/statistics.py` — fixed-horizon statistical analysis
- `engine/decision.py` — conservative decision rules
- `engine/pipeline.py` — business service wiring
- `api/main.py` — HTTP endpoints
- `main.py` — sample CLI simulation
- `tests/` — unit and API integration tests

## Next phase

Persist to PostgreSQL, add concurrency-safe idempotency and event ingestion, authentication, SRM monitoring, power/sample-size calculator, sequential testing support, web dashboard, CI, and deployment.
