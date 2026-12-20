# Contributing to Variant

## Good first issues

- [#3 · Document the Windows PowerShell quickstart](https://github.com/Arghyadevs/Variant-AB-Testing/issues/3) — update the README with local setup commands for Windows.
- [#4 · Test uneven traffic splits in the sample-size planner](https://github.com/Arghyadevs/Variant-AB-Testing/issues/4) — add focused Python tests for treatment allocation.
- [#5 · Add a runnable Node.js SDK example](https://github.com/Arghyadevs/Variant-AB-Testing/issues/5) — show how to assign a participant and record a conversion locally.

Check the issue for its steps and acceptance criteria before starting.

## Set up Variant locally

Fork [the repository](https://github.com/Arghyadevs/Variant-AB-Testing), clone your fork, and open a terminal in the checkout. Use Python 3.10 or later. Use Node.js 18 or later for SDK development. CI runs the SDK tests on Node.js 24.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m uvicorn api.main:app --reload
```

Open the [dashboard](http://127.0.0.1:8000/) or the [API explorer](http://127.0.0.1:8000/docs). The workspace dashboard uses a local SQLite database by default. Follow the [README quickstart](README.md#quickstart) to create a local account, launch an experiment, and import sample data. To develop against PostgreSQL, follow the [Docker Compose guide](README.md#self-host-with-docker-compose).

## Run the tests

Stop Uvicorn with Ctrl+C, or open a second terminal in the repository root and activate the virtual environment again. Run both suites from the repository root.

```bash
python -m pytest -q
node sdk/test-sdk.mjs
```

The Python suite runs with local test data by default, and the SDK contract tests use a mock transport. For a targeted Python run, pass the test file to pytest, such as `python -m pytest -q tests/test_phase3.py`.

[GitHub Actions](.github/workflows/tests.yml) runs both suites and a Docker Compose smoke test. The smoke test creates a PostgreSQL-backed experiment and verifies that its report survives container recreation.

## Open a pull request

1. Create a branch from your fork’s `main` and keep the change scoped to the issue.
2. Run the tests relevant to the change. For a documentation change, try the commands or links you changed.
3. Open a PR against `Arghyadevs/Variant-AB-Testing:main`. Describe what changed, how you verified it, and which issue it addresses. If it completes an issue, use a closing reference such as `Closes #3`.
