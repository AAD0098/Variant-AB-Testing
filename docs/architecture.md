# Architecture and statistical methodology

[Repository overview](../README.md) · [Documentation index](README.md)

## Variant 2.0 — SaaS and developer integration

| Phase | Implemented functionality |
|---|---|
| 1–3 | Experiment engine, sticky assignment, events, inference, CSV, planner and responsive analytics |
| 4 | Email/password registration and sign-in, secure sessions, password change, multiple workspaces, owner/editor/viewer roles, invitations, workspace admin and audit activity |
| 5 | Server-side JavaScript SDK, scoped revocable ingestion keys, assignment/event API and developer integration guide |

```mermaid
flowchart LR
    G["Guest"] --> DEMO["Synthetic read-only demo"]
    B["Signed-in dashboard"] --> AUTH["Password + session cookie"]
    AUTH --> R["Membership and role check"]
    R --> W["Selected workspace"]
    W --> S["Experiment engine"]
    C["Customer server / JS SDK"] --> K["Revocable ingestion key"]
    K --> S
    S --> P[("Neon PostgreSQL: variant_* tables")]
    S --> A["Cohort statistics and decisions"]
    A --> B
    R --> AD["Owner: members, invites, keys, audit"]
    AD --> P
    LEG["Legacy private API"] --> LP[("Separate ab_* tables")]
```

The new app is a **small-scale beta**, not an enterprise SLA. Workspace UUIDs
namespace experiment identifiers in separate `variant_ab_*` tables, so identical
slugs and event identifiers may be used independently across workspaces. Legacy
tables and routes are retained; existing legacy experiments are not automatically
assigned to a new account.

```mermaid
erDiagram
    VARIANT_USERS ||--o{ VARIANT_SESSIONS : holds
    VARIANT_USERS ||--o{ VARIANT_MEMBERS : belongs
    VARIANT_WORKSPACES ||--o{ VARIANT_MEMBERS : includes
    VARIANT_WORKSPACES ||--o{ VARIANT_KEYS : issues
    VARIANT_WORKSPACES ||--o{ VARIANT_INVITES : issues
    VARIANT_WORKSPACES ||--o{ VARIANT_AUDIT : records
    VARIANT_WORKSPACES ||..o{ VARIANT_AB_EXPERIMENTS : "UUID namespace"
    VARIANT_AB_EXPERIMENTS ||--o{ VARIANT_AB_ASSIGNMENTS : contains
    VARIANT_AB_ASSIGNMENTS ||--o{ VARIANT_AB_EVENTS : receives
```

## System architecture (original Phase 1–3 pipeline)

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

## Statistical references

- [Penn State STAT 200: Inference for Two Samples](https://online.stat.psu.edu/stat200/Lesson09)
- [NIST Engineering Statistics Handbook: Chi-Square Goodness-of-Fit Test](https://www.itl.nist.gov/div898/handbook/eda/section3/eda35f.htm)
- [Penn State STAT 509: Sample Size and Power](https://online.stat.psu.edu/stat509/Lesson08)
