# Deployment

[Repository overview](../README.md) · [Documentation index](README.md)

## Local development

After completing the [quickstart](../README.md#quickstart), install the development dependencies and try the standalone synthetic example:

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

Open [the dashboard](http://127.0.0.1:8000/) and follow the [quickstart experiment steps](../README.md#quickstart) starting at account creation. The [health endpoint](http://127.0.0.1:8000/health) should report `"storage":"postgresql"`. Set `VARIANT_PORT` in `.env` if port 8000 is in use.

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
