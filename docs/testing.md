# Testing and verification

[Repository overview](../README.md) · [Documentation index](README.md)

## Tests

GitHub Actions runs Python 3.10 and 3.12 tests, JavaScript SDK tests,
Docker Compose/PostgreSQL persistence checks (including container recreation),
and Chromium browser smoke tests on desktop (1440px) and mobile (390px and
320px). The browser tests exercise navigation, sample-size planning, report
controls, footer and responsive layout without using a production database.

```bash
python -m pytest -q
python -m unittest discover -s tests/integration -p 'test_storage.py' -v
python -m unittest discover -s tests/integration -p 'test_v2.py' -v
node sdk/test-sdk.mjs
```

Run the responsive browser suite locally:

```bash
python -m pip install -r requirements-dev.txt playwright
python -m playwright install chromium
python tests/browser/browser_smoke.py
python tests/browser/email_browser_smoke.py
```

The storage test runs against an isolated SQLite file by default. Set
`TEST_DATABASE_URL` to a dedicated disposable PostgreSQL test database to run
the repository integration test against PostgreSQL. It creates its own unique
experiment; do not point it at a database containing production records.

The normal-approximation statistical test assumes independent users and a fixed
analysis horizon. It is not a sequential test, does not correct for multiple
comparisons, and should not automatically roll out
treatments. Free hosting and database tiers have usage limits. No production SLA or dedicated monitoring is provided. V2 uses application-enforced workspace isolation and rate limits; independent penetration testing and load testing remain future work. Tests use isolated SQLite unless a separate PostgreSQL integration test database is configured.
