# Variant | A/B Testing Pipeline

A full-stack, fixed-horizon experimentation platform: define an experiment, assign participants, collect events, analyze results, and review evidence in a dashboard.

**[Live dashboard](https://ab-testing-pipeline.vercel.app/)** · **[API documentation](https://ab-testing-pipeline.vercel.app/docs)** · **[Health endpoint](https://ab-testing-pipeline.vercel.app/health)**

| Stack | Scope | Deployment |
| :--- | :--- | :--- |
| Python · FastAPI · HTML/CSS/JS | Phases 1–3 | Vercel + Neon PostgreSQL |

> The public demo is synthetic and read-only. Real experiment management requires a private API key.

## Animated pipeline overview

![Animated pipeline: experiment definition, sticky assignment, events, storage, metrics, inference and dashboard](docs/pipeline-flow.gif)

## System architecture

```mermaid
flowchart TD
    U["Experiment operator / client"] --> UI["Variant dashboard or REST client"]
    UI -->|"Same-origin HTTPS / JSON"| API["FastAPI on Vercel"]
    API --> AUTH{"Protected route?"}
    AUTH -->|"X-API-Key required"| S["Experiment service / SQLRepository"]
    AUTH -->|"Public routes"| PUB["Read-only synthetic demo / sample-size planner / health"]
    S --> L["Lifecycle and SHA-256 sticky assignment"]
    L --> I["Validated event / transactional CSV ingestion"]
    I --> DB[("Neon PostgreSQL")]
    DB --> M["Unique-user cohort aggregation"]
    S -->|"Report request"| M
    M --> T["Pooled two-proportion z-test + Wald interval"]
    M --> Q["Sample ratio mismatch check"]
    T --> D["Decision engine"]
    Q --> D
    D -->|"JSON report"| UI
    PUB -->|"Health check only"| DB
    PUB -->|"Synthetic result or estimate"| UI
    classDef entry fill:#eef2ff,stroke:#6654e8,color:#19233c
    classDef storage fill:#e7f5ff,stroke:#4284b5,color:#19233c
    classDef decision fill:#e1f7eb,stroke:#278859,color:#18342b
    class U,UI,API entry
    class DB storage
    class D decision
```

### Experiment lifecycle

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Running: Launch
    Running --> Paused: Pause
    Paused --> Running: Resume
    Running --> Completed: Complete
    Paused --> Completed: Complete
    Completed --> [*]
```

New assignments and events require a running experiment. Existing matching assignment/event retries remain idempotent through their dedicated endpoints. Completed is terminal.

### Persistence model

```mermaid
erDiagram
    AB_EXPERIMENTS ||--o{ AB_ASSIGNMENTS : contains
    AB_ASSIGNMENTS ||--o{ AB_EVENTS : receives
    AB_EXPERIMENTS {
        text experiment_id PK
        text name
        text control
        text treatment
        text primary_metric
        text status
        float treatment_allocation
        text created_at
    }
    AB_ASSIGNMENTS {
        text experiment_id PK,FK
        text user_id PK
        text variant
        text assigned_at
    }
    AB_EVENTS {
        text event_id PK
        text experiment_id FK
        text user_id FK
        text event_type
        float value
        text timestamp
    }
```

Assignments use the composite key `(experiment_id, user_id)`. Events reference that same composite key; event IDs are unique globally. The ER diagram omits the experiment description field for readability (it is stored).

### Request sequence

```mermaid
sequenceDiagram
    actor O as Operator / client
    participant A as FastAPI
    participant R as SQLRepository
    participant P as PostgreSQL
    participant E as Analysis engine
    O->>A: Create draft and launch (API key)
    A->>R: Validate / change lifecycle
    R->>P: Transaction
    O->>A: Assign participant
    A->>R: Resolve sticky assignment
    R->>P: Insert or reuse assignment
    P-->>R: Stored variant
    R-->>A: Assignment
    A-->>O: Variant
    O->>A: Record event / import CSV
    A->>R: Validate idempotency and state
    R->>P: Commit or roll back
    O->>A: Request report
    A->>R: Aggregate unique users
    R->>P: Cohort query
    P-->>R: Counts by group
    R->>E: Counts, alpha, allocation
    E-->>A: Lift, p-value, interval, SRM, verdict
    A-->>O: JSON report / dashboard
```

## Statistical methodology

Let $n_A,n_B$ be assigned-user counts and $x_A,x_B$ the numbers of unique users who triggered the primary metric.

- Conversion rates: $\hat p_A=x_A/n_A$, $\hat p_B=x_B/n_B$ (rates are reported as zero for empty groups, but inference requires both groups).
- Absolute lift: $\Delta=\hat p_B-\hat p_A$; relative lift: $\Delta/\hat p_A$ (undefined at zero baseline).
- Hypotheses: $H_0:p_A=p_B$, $H_1:p_A\ne p_B$.
- Pooled rate: $\hat p=(x_A+x_B)/(n_A+n_B)$.

$$z=\frac{\hat p_B-\hat p_A}{\sqrt{\hat p(1-\hat p)(1/n_A+1/n_B)}}$$

$$p_{value}=2\left[1-\Phi(|z|)\right]$$

The approximate interval uses the **unpooled** standard error:

$$\Delta\pm z_{1-\alpha/2}\sqrt{\frac{\hat p_A(1-\hat p_A)}{n_A}+\frac{\hat p_B(1-\hat p_B)}{n_B}}$$

Sample ratio mismatch (SRM): compare observed allocation against preplanned expected counts using Pearson's chi-square statistic with one degree of freedom. Flag when $p_{SRM}<0.01$ and expected counts are adequate.

The sample-size planner uses baseline rate, absolute minimum detectable effect, power, alpha and traffic allocation. This is approximate fixed-horizon planning, not sequential stopping.

### Reproducible synthetic example

| Metric | Control A | Treatment B |
| --- | ---: | ---: |
| Assigned users | 502 | 498 |
| Unique converters | 48 | 78 |
| Conversion rate | 9.56% | 15.66% |

| Analysis | Result |
| --- | --- |
| Absolute lift | +6.10 percentage points |
| Relative lift | +63.81% |
| Two-sided z-test | z = 2.9068; p = 0.00365 |
| 95% approximate confidence interval | +2.00 to +10.20 percentage points |
| Sample ratio check | p = 0.8993; no mismatch detected |
| Recommendation | Treatment leads (synthetic example only) |

A p-value is not the probability that a treatment is better. A significant result is not automatically a practical or causal success outside the design assumptions.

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

## Statistical references

- [Penn State STAT 200: Inference for Two Samples](https://online.stat.psu.edu/stat200/Lesson09)
- [NIST Engineering Statistics Handbook: Chi-Square Goodness-of-Fit Test](https://www.itl.nist.gov/div898/handbook/eda/section3/eda35f.htm)
- [Penn State STAT 509: Sample Size and Power](https://online.stat.psu.edu/stat509/Lesson08)
