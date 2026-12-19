# A/B Testing Pipeline · Variant

An independent implementation based on the architecture in [Data-Wizards-2026/AB-testing-Pipeline](https://github.com/Data-Wizards-2026/AB-testing-Pipeline).

## Features

* Validated experiments and lifecycle (draft → running ↔ paused → completed)
* Deterministic SHA-256 assignment, configurable traffic split, and sticky assignments
* Idempotent event ingestion, unique-user conversion metrics and lift
* Two-sided pooled two-proportion z-test, approximate confidence intervals and decision warnings
* Responsive analytics dashboard, FastAPI interactive documentation and a read-only synthetic demo
* Phase 3: experiment workspace, conversion visualization, sample ratio mismatch diagnostic, confidence selection, sample size planner, CSV import and report export
* PostgreSQL-backed experiment, assignment and event storage, with transactional consistency and API-key protection

## Local run

Python 3.10+:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
python main.py
uvicorn api.main:app --reload
```

Open http://127.0.0.1:8000/ for the dashboard or /docs for the API. Without a database URL the local demo uses
memory; set `AB_TEST_SQLITE_PATH=./ab-testing.sqlite3` for local SQLite or
`DATABASE_URL` for PostgreSQL. In deployed environments PostgreSQL is required:
there is no in-memory fallback.

## PostgreSQL deployment

Deploy the FastAPI framework on Vercel with the root `app.py` entrypoint and
requirements.txt. Connect a Neon PostgreSQL store and set:

* `DATABASE_URL` — provisioned by Neon, preferably pooled with SSL.
* `AB_API_KEY` — a strong private API credential, configured as a protected
  environment variable (never commit or include it in a URL).
* `AB_REQUIRE_POSTGRES=1` — fail closed if PostgreSQL is missing.
* `AB_REQUIRE_API_KEY=1` — fail closed if API authorization is missing.

The app initializes the three tables and index with transactional,
concurrency-safe DDL on the first database request. It uses short-lived
connections for serverless invocations. PostgreSQL primary and foreign keys
enforce experiment/user integrity; retrying the same event ID and payload is
idempotent. A different payload with the same ID is rejected.

**API routes**

| Method | Path | Purpose |
|---|---|---|
| GET | / | Professional dashboard |
| GET | /docs | Interactive Swagger documentation |
| GET | /health | Storage readiness (includes schema verification) |
| GET | /demo | Synthetic example, never writes to the database |
| POST | /experiments | Create experiment |
| GET | /experiments | List experiments |
| POST | /experiments/{id}/status/{status} | Change lifecycle |
| POST | /experiments/{id}/assign/{user_id} | Assign user |
| POST | /events | Record event |
| GET | /experiments/{id}/report | Statistical report with allocation diagnostic |
| POST | /experiments/{id}/import | Transactional CSV batch import |
| POST | /planner | Fixed-horizon sample size estimate |

All experiment and event endpoints require `X-API-Key` when deployed. In Swagger,
use **Authorize** to provide it. Use the project's authorized environment
settings to manage/rotate the API key. The synthetic demo and health endpoints
are safe to visit without the application key, subject to hosting protection.

## Dashboard workflow (Phase 3)

1. Open the home page. The default sample experiment is synthetic and read-only.
2. Choose **Connect workspace** and enter the deployment's private API key.
   The UI keeps it only in tab memory; reload or disconnect clears it.
   If the production key was configured as a Vercel Sensitive variable, its original
   value may not be viewable. Replace it with a strong key you control in the
   Vercel project Environment Variables and redeploy before connecting.
3. Create a draft, set the metric and treatment allocation, and launch it.
4. Assign users and record events, or upload CSV with header
   `user_id,event_id,event_type,value` (value is optional). Blank event ID and type
   create assignment-only rows. IDs are pseudonymous. A batch supports up to 500
   rows / 180 KB; matching event retries are idempotent and conflicts roll back
   the whole batch. Imported users are assigned by the existing deterministic
   engine, not a supplied variant. Configure SQLite or PostgreSQL for imports.
5. Review the conversion rate, lift, p-value, confidence interval, and allocation
   diagnostic. Download the current report as CSV. The sample size planner works
   without a key and uses absolute percentage-point effect size.
6. Complete the experiment only after its preplanned analysis horizon.

Sample ratio mismatch uses a one-degree-of-freedom Pearson chi-square diagnostic
with a 0.01 threshold and expected group counts of at least five. A mismatch
suppresses winner recommendations until investigated. A pass does not prove
randomization is valid. Sample size estimates are approximate, and do not
account for clustering, attrition, sequential testing, or multiple comparisons.

### Tests

```bash
python -m pytest -q
python -m unittest discover -s tests -p 'test_storage.py' -v
```

The storage test runs against an isolated SQLite file by default. Set
`TEST_DATABASE_URL` to a dedicated disposable PostgreSQL test database to run
the repository integration test against PostgreSQL. It creates its own unique
experiment; do not point it at a database containing production records.

The normal-approximation statistical test assumes independent users and a fixed
analysis horizon. It is not a sequential test, does not correct for multiple
comparisons, and should not automatically roll out
treatments. Free hosting and database tiers have usage limits. No production
SLA, multi-tenant authorization, rate limiting, or dedicated monitoring is provided.
The dashboard uses shared single-workspace API-key authorization, not user accounts.
Phase 3 unit tests use SQLite unless a separate PostgreSQL integration test is configured.
