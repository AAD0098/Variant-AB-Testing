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

| Guide | Contents |
|---|---|
| [Quickstart](#quickstart) | Run a first experiment locally |
| [Dashboard workflow](docs/dashboard.md) | Experiments, CSV imports, reporting |
| [Architecture and statistics](docs/architecture.md) | System design, workspace isolation and methodology |
| [SDK and V2 API](docs/sdk.md) | API integration and examples |
| [Authentication and email](docs/authentication.md) | Google OAuth, Resend, password recovery |
| [Deployment](docs/deployment.md) | Docker Compose and PostgreSQL on Vercel |
| [Testing](docs/testing.md) | Python, SDK, PostgreSQL and responsive UI |
| [Roadmap](docs/roadmap.md) | Implemented and planned functionality |
| [Contributing](CONTRIBUTING.md) | Developer workflow |
| [Security policy](SECURITY.md) | Responsible disclosure |

> Variant is a small-scale open-source beta using fixed-horizon inference. It is not an enterprise SLA or a sequential testing engine. The legacy API remains isolated and requires its original key.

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

[Self-host with PostgreSQL](#self-host-with-docker-compose) · [API explorer](http://127.0.0.1:8000/docs) · [JavaScript SDK](docs/sdk.md#javascript-sdk-nodejs-18) · [Run the tests](docs/testing.md#tests) · [MIT License](LICENSE)

## Animated pipeline overview

![Animated pipeline: experiment definition, sticky assignment, events, storage, metrics, inference and dashboard](docs/pipeline-flow.gif)

## Repository structure

```text
api/          FastAPI application
  routes/     HTTP endpoints by feature
  schemas/    Validated request models
  services/   Email, OAuth and shared helpers
  dependencies/  Storage, session and access dependencies
  ui/         Bundled HTML, CSS and JavaScript
  assets/     Logos and SDK download
database/     SQLite and PostgreSQL persistence
engine/       Experiment lifecycle, assignment, metrics and statistics
sdk/          Server-side JavaScript client and contract tests
tests/        unit/, integration/ and browser/ suites
docs/         Developer guides, screenshots and sample CSV
.github/      CI workflows and contribution templates
app.py        Vercel entry point
```

## Variant 2.0 — SaaS and developer integration

Read the [workspace and integration architecture](docs/architecture.md).

### JavaScript SDK (Node.js 18+)

Use the [SDK guide](docs/sdk.md#javascript-sdk-nodejs-18) to integrate a server with scoped ingestion keys.

### V2 API

See the [V2 API reference](docs/sdk.md#v2-api) and the live interactive [OpenAPI docs](https://variant.arghyadevs.dev/docs).

### Email verification and password reset

See the [transactional email guide](docs/authentication.md#email-verification-and-password-reset), including Resend and SMTP configuration.

### Sign in with Google

See the [Google OAuth setup and troubleshooting guide](docs/authentication.md#sign-in-with-google).

## System architecture (original Phase 1–3 pipeline)

The [architecture guide](docs/architecture.md) includes diagrams of both the original pipeline and the workspace platform.

## Statistical methodology

See the [statistical methodology](docs/architecture.md#statistical-methodology) and limitations.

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

Follow the [Docker Compose setup](docs/deployment.md#self-host-with-docker-compose) to start a persistent PostgreSQL-backed installation.

## PostgreSQL deployment on Vercel

Follow the [Vercel deployment guide](docs/deployment.md#postgresql-deployment-on-vercel).

## Dashboard workflow (Variant 2.0)

Read the [full dashboard walkthrough](docs/dashboard.md), including CSV import troubleshooting.

### Tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
node sdk/test-sdk.mjs
```

See the [testing guide](docs/testing.md) for the PostgreSQL and desktop/mobile browser suites.

---

<div align="center">

**Built by [Arghyadip Pakhira](https://github.com/Arghyadevs).**

[Live demo](https://variant-ab-testing.vercel.app/) · [Report an issue](https://github.com/Arghyadevs/Variant-AB-Testing/issues) · [Contribute](CONTRIBUTING.md) · [MIT License](LICENSE)

</div>
