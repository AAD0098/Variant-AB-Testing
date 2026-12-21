<div align="center">

<img src="docs/variant-logo.png" alt="Variant logo" width="100">

# Variant 2.0

**Run experiments. Measure outcomes. Make decisions with confidence.**

An open-source A/B testing platform for developers and product teams.
Plan experiments, assign participants, ingest conversion events, and analyze
results in one workspace.

[![Tests](https://github.com/Arghyadevs/Variant-AB-Testing/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Arghyadevs/Variant-AB-Testing/actions/workflows/tests.yml)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![MIT License](https://img.shields.io/badge/License-MIT-8B5CF6)](LICENSE)

**[Explore the live demo](https://variant-ab-testing.vercel.app/)** · [API reference](https://variant-ab-testing.vercel.app/docs) · [Storage health](https://variant-ab-testing.vercel.app/health) · [Download SDK](sdk/variant-sdk.mjs) · [Self-host](#self-host-with-docker-compose)

</div>

---

## Product showcase

[![Variant 2.0 experiment dashboard with conversion rates, participant counts, lift, significance and workspace navigation](docs/screenshots/dashboard.jpg)](https://variant-ab-testing.vercel.app/)

*The redesigned dashboard, captured from the live read-only demo. [View the full-page dashboard with footer](docs/screenshots/overview.jpg).*

> [!NOTE]
> The public demo uses synthetic data and is read-only. The displayed lift and statistical results are examples, not real customer outcomes. Create an account to run experiments in a private workspace.

<details>
<summary><strong>Explore more screenshots: analytics, planner and SDK</strong></summary>

### Statistical analysis & storage status

![Conversion comparison, traffic allocation, confidence interval, performance table, developer links and PostgreSQL status in the footer](docs/screenshots/analytics.jpg)

Review conversion rates, confidence intervals and allocation diagnostics in one view. The footer provides developer resources, project links and live storage status.

### Sample size planner

![Sample size planner with baseline conversion rate, detectable lift, confidence, power and treatment traffic inputs](docs/screenshots/planner.jpg)

Estimate participant requirements before running a fixed-horizon experiment.

### SDK & integrations

![Server-side SDK setup instructions, code example, download link and workspace-scoped ingestion key panel](docs/screenshots/integrations.jpg)

Connect a backend using the JavaScript SDK, copy integration examples, and manage scoped ingestion keys as a workspace owner.

</details>

*Screenshots captured on 20 December 2026. The responsive UI also supports compact mobile navigation, animated charts and reduced-motion preferences.*

## What Variant offers

| Capability | What you can do |
|---|---|
| Experiment management | Create drafts, configure traffic splits, and launch, pause, or complete tests. |
| Reliable assignment and ingestion | Use deterministic sticky assignments, idempotent event tracking and transactional CSV imports. |
| Statistical intelligence | Compare unique-user conversion rates, absolute/relative lift, two-sided z-tests, confidence intervals and sample ratio diagnostics. |
| Experiment planning | Estimate sample sizes from baseline conversion, minimum detectable lift, statistical power and confidence. |
| Developer integration | Use the server-side JavaScript SDK, FastAPI endpoints and revocable workspace-scoped ingestion keys. |
| Private workspaces | Manage owner/editor/viewer permissions, invites, sessions and audit activity. |
| Responsive dashboard | Explore a dark interface with data-driven charts, concise KPIs, mobile navigation and accessible controls. |

**Technology:** Python 3.10+ · FastAPI · HTML/CSS/JavaScript · SQLite for local development · PostgreSQL (Neon) on Vercel · Docker Compose · Playwright / GitHub Actions

## Documentation

| Getting started | Technical reference |
|---|---|
| [Quickstart](#quickstart) | [Architecture](#system-architecture-original-phase-13-pipeline) |
| [Dashboard workflow](#dashboard-workflow-variant-20) | [Statistical methodology](#statistical-methodology) |
| [JavaScript SDK](#javascript-sdk-nodejs-18) | [V2 API](#v2-api) |
| [Local development](#local-development) | [Self-host with Docker Compose](#self-host-with-docker-compose) |
| [Deploy with PostgreSQL](#postgresql-deployment-on-vercel) | [Testing and verification](#tests) |
| [Contributing](CONTRIBUTING.md) | [Security policy](SECURITY.md) |

> Variant is a small-scale open-source beta using fixed-horizon inference. It is not an enterprise SLA or a sequential testing engine. The legacy Phase 3 API remains isolated and requires its original key.

## Quickstart

Run Variant locally with Python 3.10 or later. The dashboard uses SQLite by default, so you can try a full experiment on your machine.

**Bash**

```bash
git clone https://github.com/Arghyadevs/Variant-AB-Testing.git
cd Variant-AB-Testing
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn api.main:app --reload
```

**Windows PowerShell** — From the root of a fresh clone, use Python 3.10 or later. Calling the virtual environment's interpreter directly skips activation and leaves your execution policy unchanged.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn api.main:app --reload
```

With the server running, follow these steps on either platform.

1. Open [the local dashboard](http://127.0.0.1:8000/). Select **Sign in / Create account**, then **Create account** to set up a local workspace. Use a test address such as `you@example.test` and a password of at least 12 characters.
2. Select **New experiment**. Enter a name such as `Quickstart` and the experiment ID `quickstart`. Keep the default variants, 50% treatment traffic, and `conversion` as the primary event. Select **Create draft**, then **Launch** for that experiment under **Experiments**.
3. Open [quickstart.csv](docs/quickstart.csv) and select **Download raw file** to save the sample, or copy the rows below into `quickstart.csv`. Open **Data ingestion**, select **Quickstart**, choose the file under **Import CSV batch**, then select **Import and assign**. The row for `visitor-2` adds an assignment with no conversion.

   ```csv
   user_id,event_id,event_type,value
   visitor-1,event-1,conversion,1
   visitor-2,,,
   ```

4. In **Overview**, select **Quickstart**. The report should show two participants and one conversion. This small sample demonstrates the workflow. Run a properly sized experiment before drawing conclusions about lift.

[Self-host with PostgreSQL](#self-host-with-docker-compose) · [API explorer](http://127.0.0.1:8000/docs) · [JavaScript SDK](#javascript-sdk-nodejs-18) · [Run the tests](#tests) · [MIT License](LICENSE)

## Animated pipeline overview

![Animated pipeline: experiment definition, sticky assignment, events, storage, metrics, inference and dashboard](docs/pipeline-flow.gif)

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

### Hosted dashboard and integration

1. Open the live dashboard and select **Sign in / Create account**, then **Create account**.
2. A personal workspace is created automatically. Create and launch an experiment.
3. Open **SDK & integrations** and create a server-side ingestion key; copy it
   once and place it in your server's secret environment variables.
4. Download [the JavaScript SDK](sdk/variant-sdk.mjs) and integrate your own application.
5. Use **Workspace admin** to invite editors or viewers, remove members, and review an audit log.
6. Use **Account & settings** to create or join workspaces and change your password.

### JavaScript SDK (Node.js 18+)

### Try it locally

Start the [local server](#quickstart) and launch a fresh experiment with ID
`sdk-demo` and primary event `conversion`. In **SDK & integrations**, create a
server-side ingestion key for the same workspace. Set `VARIANT_KEY` in a
second terminal using your secret manager. From the repository root, run
[the example](sdk/example.mjs) with Node.js 18+ (no npm install required).

```sh
node sdk/example.mjs sdk-demo
```

Replace `sdk-demo` with the ID of a running experiment whose primary event is
`conversion`. The example records a `conversion` event, so the report counts it
only when that event matches the experiment’s primary event. Run the command
twice and check **Overview**. The example reuses the same participant and event
IDs, so a fresh experiment still shows one participant and one conversion.

### Integrate with your server

Download `sdk/variant-sdk.mjs` or use the dashboard download action. The key is
only for a trusted server. Never put it in HTML, frontend bundles, a mobile app,
or a public Git repository. Use your own backend to serve browser variant
decisions and record validated conversions.

```js
import { VariantClient } from "./variant-sdk.mjs";
const variant = new VariantClient({
  baseUrl: "https://variant-ab-testing.vercel.app",
  apiKey: process.env.VARIANT_KEY
});
const { variant: group } = await variant.assign("checkout-v2", "visitor-42");
// Your application serves group A or B. After a real conversion:
await variant.track({
  experimentId: "checkout-v2",
  userId: "visitor-42",
  eventId: "order-42",
  eventType: "conversion"
});
```

Use a pseudonymous participant ID and a stable, unique event ID per experiment
for retries. The SDK uses HTTPS and rejects redirects. Both `assign()` and
`track()` time out after 10 seconds by default. To change the timeout, pass
`timeoutMs` to `new VariantClient`, for example `timeoutMs: 750` for 750 ms.
Use an integer from 1 to 2147483647 milliseconds. The SDK does not retry
automatically. If you retry a request, use the same identifiers.
Public SDK endpoints accept only ingestion credentials, not admin privileges.

### V2 API

| Method | Path | Access |
|---|---|---|
| GET | /api/v2/health | Public schema health |
| POST | /api/v2/auth/signup, /auth/login, /auth/logout | Same-origin auth |
| GET | /api/v2/me | Session |
| POST | /api/v2/auth/password | Session |
| POST | /api/v2/auth/email/resend, /api/v2/auth/email/verify | Session |
| POST | /api/v2/auth/forgot-password, /api/v2/auth/reset-password | Same-origin recovery |
| GET | /api/v2/auth/options | Public sign-in availability |
| POST | /api/v2/auth/google/start, /api/v2/auth/google/link | Same-origin sign-in / session and current password respectively |
| POST | /api/v2/workspaces, /workspaces/join | Session |
| GET/POST | /api/v2/experiments | Member / editor respectively |
| POST | /api/v2/experiments/{id}/status/{status} | Editor |
| POST | /api/v2/experiments/{id}/assign/{user_id} | Editor |
| POST | /api/v2/events, /experiments/{id}/import | Editor |
| GET | /api/v2/experiments/{id}/report | Member |
| GET/POST/DELETE | /api/v2/keys (DELETE uses /keys/{id}) | Owner |
| GET | /api/v2/members, /audit | Owner |
| POST | /api/v2/invites | Owner; optional email delivery requires verified address |
| DELETE | /api/v2/members/{id} | Owner |
| POST | /api/v2/sdk/assign, /sdk/track | Scoped bearer ingestion key |
| POST | /api/v2/admin/claim | Session + private one-time setup secret |
| GET | /api/v2/admin/summary | Platform administrator |

Session operations use an HttpOnly SameSite cookie (Secure on HTTPS), with
`X-Workspace-ID` for workspace routes and `X-Variant-Request: 1` for mutating
requests. No cross-origin session API is enabled. Passwords use salted PBKDF2
SHA-256 with 600,000 iterations. Session, invitation and ingestion credentials
are stored as hashes; keys are shown only once. A fixed-window database-backed
rate limit protects sign-up, login, sensitive actions and ingestion. Limits are
beta safeguards, not a replacement for infrastructure-level abuse protection.

**Platform operator setup:** Workspace owners automatically have the workspace
admin area. For global platform totals, configure a randomly generated
`VARIANT_ADMIN_SETUP_TOKEN` (32+ characters) as a private production environment
variable, redeploy, sign into your own account, and enter the token under
**Account & settings → Platform administration**. Only a single database-backed
claim is permitted; remove the token and redeploy after successful setup.

### Email verification and password reset

Set `VARIANT_PUBLIC_URL` to your dashboard’s HTTPS origin and `VARIANT_EMAIL_FROM`
to a sender authorized by your mail provider, for example
`accounts@example.com` (automatically displayed as Variant) or
`Variant <accounts@example.com>`. HTTP is allowed for local loopback
testing. Choose one delivery method.

- Set `VARIANT_RESEND_API_KEY` to use Resend over HTTPS. On Vercel, add the
  values as private environment variables and redeploy.
- For self-hosted SMTP, set `VARIANT_SMTP_HOST` and, if necessary,
  `VARIANT_SMTP_PORT` (defaults to 465). The relay must support implicit TLS.
  Set both `VARIANT_SMTP_USER` and `VARIANT_SMTP_PASSWORD` if it requires login.
  Docker Compose reads these settings from the project's `.env`.

Variant renders version-controlled, responsive HTML emails using its own
`/variant-logo.png` asset and a plain-text alternative on both transports.
See the real rendered password-reset email in
[desktop](docs/screenshots/email-reset-desktop.png) and
[mobile](docs/screenshots/email-reset-mobile.png) previews (synthetic test data).
No external font or tracking pixel is included by the application. In Resend,
verify your sending domain, use a sending-enabled API key, and **turn off both
open and click tracking** for transactional mail. Do not enable link rewriting
on any other mail relay; account links contain private, single-use credentials.
The configured public origin determines every logo and action URL, not request
headers. The logo may be hidden by recipients' image-blocking settings, but the
email still contains readable brand text and usable actions.

| Email | Trigger |
|---|---|
| Verify email | Password signup or manual verification resend |
| Welcome | First successful email verification or new Google sign-up |
| Reset password | Forgot password for a verified password account |
| Password changed | Successful reset or authenticated password change for a verified address |
| Workspace invitation | Verified workspace owner explicitly enters a recipient when creating an invite |

Under **Workspace admin → Invite a teammate**, verified owners with a
configured mail provider can optionally enter one recipient email address.
The existing 24-hour, one-use code is still returned for private manual sharing;
it is a bearer credential, not bound to an email address. The code is included
in the email rather than a URL and must be kept private. Email invitations
are limited to five requests per owner and three requests per recipient
per hour. Blank recipient fields preserve the non-email invitation workflow.

Delivery is best-effort and performed after the account action. An accepted
reset request or created invitation does not guarantee inbox delivery. Check
Resend's delivery logs and the recipient's inbox/spam folder. Background
failures are logged without recipient addresses, recovery tokens, or API keys.

New accounts
receive a verification link when mail is configured. Existing users can sign
in and choose **Send verification email** under **Account & settings**. Open
the verification link and confirm it while signed in to the same account.
Existing workspaces and local email/password sign-in continue to work on
installations without a mail provider.

**Forgot password?** sends a link only for a verified address. Links expire
after 30 minutes for password reset and 24 hours for verification. Variant
stores only link token digests. Completing a reset invalidates outstanding
reset links and signs that account out of all existing sessions.

Do not send personal or sensitive information as event identifiers.

### Sign in with Google

Create a Google OAuth client with application type **Web application** and
add your exact redirect URI as shown below. Configure the consent screen
and add test users if the Google OAuth app is in testing mode.

Set `VARIANT_GOOGLE_CLIENT_ID` and `VARIANT_GOOGLE_CLIENT_SECRET` privately on
Vercel and redeploy, or place them in the local `.env` for Docker Compose.
Keep separate credentials and redirect URIs for different deployment origins.
For development you can register a loopback HTTP callback such as
`http://127.0.0.1:8000/api/v2/auth/google/callback`. Start sign-in from the
same origin that you registered. Email/password sign-in works without Google
configuration.

- New Google users can select **Sign in with Google** to create a workspace.
  Google-only accounts sign in through Google and recover access there.
- Existing users sign in with their Variant password and open
  **Account & settings → Link Google account**. They confirm their current
  password and choose the Google account to link. This preserves their
  Variant account, workspace memberships and password sign-in.
- Variant uses Google’s stable account identifier and never links identities
  just because the email addresses match. Requests use a one-time browser-bound
  state, PKCE and an OpenID Connect nonce. Variant does not store Google access
  or refresh tokens.

#### Troubleshoot sign-in on a custom domain

For a dashboard at `https://variant.example.com`, check these two settings:

| Where | Value |
| --- | --- |
| Vercel project → Settings → Environment Variables → Production → `VARIANT_PUBLIC_URL` | `https://variant.example.com` (origin only) |
| Google OAuth web client → Authorized redirect URIs | `https://variant.example.com/api/v2/auth/google/callback` |

Set `VARIANT_GOOGLE_CLIENT_ID` and `VARIANT_GOOGLE_CLIENT_SECRET` for the same
client in Production. Redeploy Production after changing any of the three
variables.

Open `https://variant.example.com/api/v2/auth/options` in your browser
(`GET /api/v2/auth/options`). A response of `{"google_enabled": true}` means
Variant accepted the origin and found both client settings. To verify Google
accepts them, complete a sign-in from the custom domain.

- **Button missing** — If the request returns `false` for `google_enabled`,
  check for missing or blank client settings and a public URL with a path
  such as `/dashboard`. If the request fails, check that the domain serves
  the deployed API.
- **“Start Google sign-in from the configured dashboard URL”** — Compare the
  browser's scheme, host and port with `VARIANT_PUBLIC_URL`. Open the custom
  domain directly if you still have the old hosting URL bookmarked.
- **Google reports `redirect_uri_mismatch`** — Find the web client matching
  the deployed client ID. Check its full callback against the table, including
  the scheme, host and path, with no trailing slash.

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

## Features

* Validated experiments and lifecycle (draft → running ↔ paused → completed)
* Deterministic SHA-256 assignment, configurable traffic split, and sticky assignments
* Idempotent event ingestion, unique-user conversion metrics and lift
* Two-sided pooled two-proportion z-test, approximate confidence intervals and decision warnings
* Responsive analytics dashboard, FastAPI interactive documentation and a read-only synthetic demo
* Phase 3: experiment workspace, conversion visualization, sample ratio mismatch diagnostic, confidence selection, sample size planner, CSV import and report export
* PostgreSQL-backed experiment, assignment and event storage, with transactional consistency and API-key protection
* Phase 4–5: isolated workspaces, sessions, invitations, RBAC, audit, revocable ingestion keys and JavaScript SDK

## Local development

After completing the [quickstart](#quickstart), install the development dependencies and try the standalone synthetic example:

```bash
python -m pip install -r requirements-dev.txt
python main.py
```

Without a database URL, the **legacy API** uses in-memory storage and V2 uses `variant-local.sqlite3`.
Set `AB_TEST_SQLITE_PATH=./ab-testing.sqlite3` to use a shared local SQLite file, or set `DATABASE_URL` to use PostgreSQL.
Deployed environments require PostgreSQL.

## Self-host with Docker Compose

Install Docker with the Compose v2 plugin. From a fresh clone, run these commands in a shell with OpenSSL:

```bash
git clone https://github.com/Arghyadevs/Variant-AB-Testing.git
cd Variant-AB-Testing

# Create a private .env without overwriting an existing one.
(
  umask 077
  set -C
  printf 'VARIANT_POSTGRES_PASSWORD=%s\nAB_API_KEY=%s\n' \
    "$(openssl rand -hex 32)" "$(openssl rand -hex 32)" > .env
)

docker compose up --build --wait
```

If you already have a `.env`, add a generated `VARIANT_POSTGRES_PASSWORD` and set a strong `AB_API_KEY` there. The key is for the legacy API. The dashboard uses workspace accounts.

Open [the dashboard](http://127.0.0.1:8000/) and follow the [quickstart experiment steps](#quickstart) starting at account creation. The [health endpoint](http://127.0.0.1:8000/health) should report `"storage":"postgresql"`. Set `VARIANT_PORT` in `.env` if port 8000 is in use.

`docker compose down` stops the stack and keeps your data. `docker compose up --wait` starts it again with the same PostgreSQL volume. Keep the same database password for an existing volume. To change it, rotate the PostgreSQL role password and update `.env` together. Back up the database before upgrades or maintenance. `docker compose down --volumes` deletes the database volume.

The dashboard binds to loopback and PostgreSQL stays on the Compose network. For remote access, put a TLS reverse proxy on the host in front of the dashboard. Have it set the forwarded scheme and client address and configure `VARIANT_FORWARDED_ALLOW_IPS` with only your proxy's address as seen from the app container.

## PostgreSQL deployment on Vercel

Deploy the FastAPI framework on Vercel with the root `app.py` entrypoint and
requirements.txt. Connect a Neon PostgreSQL store and set:

* `DATABASE_URL` — provisioned by Neon, preferably pooled with SSL.
* `AB_API_KEY` — a strong private API credential, configured as a protected
  environment variable (never commit or include it in a URL).
* `AB_REQUIRE_POSTGRES=1` — fail closed if PostgreSQL is missing.
* `AB_REQUIRE_API_KEY=1` — fail closed if API authorization is missing.

Use an isolated PostgreSQL database and independent credentials for preview
deployments; never run preview or test workloads against production data.
Check [V2 schema health](https://variant-ab-testing.vercel.app/api/v2/health)
and the dashboard's storage indicator after deploying.

The app initializes separate V1 and V2 schemas with transactional,
concurrency-safe DDL on the first database request. It uses short-lived
connections for serverless invocations. PostgreSQL primary and foreign keys
enforce experiment/user integrity; retrying the same event ID and payload is
idempotent. A different payload with the same ID is rejected.

**Legacy Phase 1–3 API routes (retained)**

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

## Dashboard workflow (Variant 2.0)

Sign in or create an account. Select a workspace, create and launch a draft,
assign users and record events, or upload CSV with header
`user_id,event_id,event_type,value` (value optional). Blank event ID and type
create assignment-only rows. A batch supports up to 500 rows / 180 KB; matching
event retries are idempotent and conflicts roll back the whole batch. Imported
users are assigned by the deterministic engine, not a supplied variant.
Review the conversion rate, lift, p-value, confidence interval and allocation
diagnostic; export the current report as CSV. The sample size planner is public.
Complete the experiment only after its preplanned analysis horizon.

Sample ratio mismatch uses a one-degree-of-freedom Pearson chi-square diagnostic
with a 0.01 threshold and expected group counts of at least five. A mismatch
suppresses winner recommendations until investigated. A pass does not prove
randomization is valid. Sample size estimates are approximate, and do not
account for clustering, attrition, sequential testing, or multiple comparisons.

### Troubleshoot CSV imports

CSV uploads require the three header columns `user_id`, `event_id`, and
`event_type`. The fourth column, `value`, is optional and defaults to `1` when
omitted or left blank. See [docs/quickstart.csv](docs/quickstart.csv) for a
working sample file.

Common validation errors and how to fix them:

- **Missing or unexpected header** (`CSV columns must be user_id,event_id,event_type and optional value`):
  Include `user_id`, `event_id`, and `event_type` exactly once, and remove any
  extra columns other than the optional `value` column.
- **Only one event field populated** (`Row N: event_id and event_type must both be populated or both empty`):
  Leave both `event_id` and `event_type` blank for an assignment-only row, or
  populate both fields to record an event.
- **Invalid `value`** (`Row N: invalid value` or `Row N: value must be finite and nonnegative`):
  Leave `value` blank to default to `1`, or provide a finite numeric value
  greater than or equal to `0` (no currency symbols, text, `NaN`, `Infinity`,
  or negative numbers).

Example showing one synthetic assignment-only row (both event fields blank) and
one synthetic event row (both event fields populated with a nonnegative numeric
`value`):

```csv
user_id,event_id,event_type,value
sample-user-1,,,
sample-user-2,sample-evt-1,conversion,1.5
```

### Tests

GitHub Actions runs Python 3.10 and 3.12 tests, JavaScript SDK tests,
Docker Compose/PostgreSQL persistence checks (including container recreation),
and Chromium browser smoke tests on desktop (1440px) and mobile (390px and
320px). The browser tests exercise navigation, sample-size planning, report
controls, footer and responsive layout without using a production database.

```bash
python -m pytest -q
python -m unittest discover -s tests -p 'test_storage.py' -v
python -m unittest discover -s tests -p 'test_v2.py' -v
node sdk/test-sdk.mjs
```

Run the responsive browser suite locally:

```bash
python -m pip install -r requirements-dev.txt playwright
python -m playwright install chromium
python tests/browser_smoke.py
python tests/email_browser_smoke.py
```

The storage test runs against an isolated SQLite file by default. Set
`TEST_DATABASE_URL` to a dedicated disposable PostgreSQL test database to run
the repository integration test against PostgreSQL. It creates its own unique
experiment; do not point it at a database containing production records.

The normal-approximation statistical test assumes independent users and a fixed
analysis horizon. It is not a sequential test, does not correct for multiple
comparisons, and should not automatically roll out
treatments. Free hosting and database tiers have usage limits. No production SLA or dedicated monitoring is provided. V2 uses application-enforced workspace isolation and rate limits; independent penetration testing and load testing remain future work. Tests use isolated SQLite unless a separate PostgreSQL integration test database is configured.

## Statistical references

- [Penn State STAT 200: Inference for Two Samples](https://online.stat.psu.edu/stat200/Lesson09)
- [NIST Engineering Statistics Handbook: Chi-Square Goodness-of-Fit Test](https://www.itl.nist.gov/div898/handbook/eda/section3/eda35f.htm)
- [Penn State STAT 509: Sample Size and Power](https://online.stat.psu.edu/stat509/Lesson08)

---

<div align="center">

**Built by [Arghyadip Pakhira](https://github.com/Arghyadevs).**

[Live demo](https://variant-ab-testing.vercel.app/) · [Report an issue](https://github.com/Arghyadevs/Variant-AB-Testing/issues) · [Contribute](CONTRIBUTING.md) · [MIT License](LICENSE)

</div>
