"""Guard the established HTTP contract when routes are reorganized."""
from fastapi.testclient import TestClient

from api.main import app


def test_existing_api_routes_remain_available():
    schema = app.openapi()
    actual = {(method.upper(), path) for path, methods in schema["paths"].items()
              for method in methods}
    expected = {
        ('DELETE', '/api/v2/keys/{kid}'),
        ('DELETE', '/api/v2/members/{uid}'),
        ('GET', '/api/v2/admin/summary'),
        ('GET', '/api/v2/audit'),
        ('GET', '/api/v2/auth/options'),
        ('GET', '/api/v2/experiments'),
        ('GET', '/api/v2/experiments/{eid}/report'),
        ('GET', '/api/v2/health'),
        ('GET', '/api/v2/keys'),
        ('GET', '/api/v2/me'),
        ('GET', '/api/v2/members'),
        ('GET', '/demo'),
        ('GET', '/experiments'),
        ('GET', '/experiments/{experiment_id}/report'),
        ('GET', '/health'),
        ('POST', '/api/v2/admin/claim'),
        ('POST', '/api/v2/auth/email/resend'),
        ('POST', '/api/v2/auth/email/verify'),
        ('POST', '/api/v2/auth/forgot-password'),
        ('POST', '/api/v2/auth/google/link'),
        ('POST', '/api/v2/auth/google/start'),
        ('POST', '/api/v2/auth/login'),
        ('POST', '/api/v2/auth/logout'),
        ('POST', '/api/v2/auth/password'),
        ('POST', '/api/v2/auth/reset-password'),
        ('POST', '/api/v2/auth/signup'),
        ('POST', '/api/v2/events'),
        ('POST', '/api/v2/experiments'),
        ('POST', '/api/v2/experiments/{eid}/assign/{participant}'),
        ('POST', '/api/v2/experiments/{eid}/import'),
        ('POST', '/api/v2/experiments/{eid}/status/{status}'),
        ('POST', '/api/v2/invites'),
        ('POST', '/api/v2/keys'),
        ('POST', '/api/v2/sdk/assign'),
        ('POST', '/api/v2/sdk/track'),
        ('POST', '/api/v2/workspaces'),
        ('POST', '/api/v2/workspaces/join'),
        ('POST', '/events'),
        ('POST', '/experiments'),
        ('POST', '/experiments/{experiment_id}/assign/{user_id}'),
        ('POST', '/experiments/{experiment_id}/import'),
        ('POST', '/experiments/{experiment_id}/status/{status}'),
        ('POST', '/planner'),
    }
    assert expected <= actual


def test_bundled_web_routes_preserve_security_and_content_types():
    with TestClient(app) as client:
        for path, content_type in {
            "/": "text/html",
            "/dashboard.css": "text/css",
            "/dashboard.js": "application/javascript",
            "/variant-logo.png": "image/png",
            "/favicon.ico": "image/png",
            "/google-g.png": "image/png",
            "/variant-sdk.mjs": "application/javascript",
        }.items():
            response = client.get(path)
            assert response.status_code == 200
            assert response.headers["content-type"].startswith(content_type)
            assert response.headers["x-content-type-options"] == "nosniff"
            assert response.content
        home = client.get("/")
        assert home.headers["cache-control"] == "no-store"
        assert "default-src 'self'" in home.headers["content-security-policy"]
        assert home.headers["referrer-policy"] == "no-referrer"
        sdk = client.get("/variant-sdk.mjs")
        assert sdk.headers["content-disposition"] == "attachment; filename=variant-sdk.mjs"

def test_release_version_is_consistent(monkeypatch, tmp_path):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("POSTGRES_URL", raising=False)
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.delenv("AB_REQUIRE_POSTGRES", raising=False)
    monkeypatch.setenv("AB_TEST_SQLITE_PATH", str(tmp_path / "version.sqlite3"))
    assert app.openapi()["info"]["version"] == "2.1.0"
    with TestClient(app) as client:
        assert client.get("/api/v2/health").json()["version"] == "2.1"
        assert "Variant 2.1" in client.get("/").text
        assert "Variant 2.1, server-side JavaScript SDK" in client.get("/variant-sdk.mjs").text
