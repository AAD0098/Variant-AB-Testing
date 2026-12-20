"""Account recovery and verification with real storage and a test mail relay."""
from concurrent.futures import ThreadPoolExecutor
import json
from urllib.parse import parse_qs, urlsplit

from fastapi.testclient import TestClient
import pytest

from api.account_email import get_mailer
from api.main import app
from api.v2 import _store
from database import workspaces

AUTH = "/api/v2/auth"
ME = "/api/v2/me"
HEADERS = {"X-Variant-Request": "1"}
EMAIL = "alex@example.test"
PASSWORD = "initial-password"
NEW_PASSWORD = "replacement-password"


@pytest.fixture
def recovery(tmp_path, monkeypatch):
    db_path = str(tmp_path / "accounts.sqlite3")
    for var in ("DATABASE_URL", "POSTGRES_URL", "VERCEL", "AB_REQUIRE_POSTGRES",
                "VARIANT_RESEND_API_KEY", "VARIANT_SMTP_USER", "VARIANT_SMTP_PASSWORD"):
        monkeypatch.delenv(var, raising=False)
    config = {
        "AB_TEST_SQLITE_PATH": db_path,
        "VARIANT_PUBLIC_URL": "https://variant.example.test",
        "VARIANT_EMAIL_FROM": "accounts@example.test",
        "VARIANT_SMTP_HOST": "relay.example.test",
        "VARIANT_SMTP_PORT": "465",
    }
    for key, value in config.items():
        monkeypatch.setenv(key, value)
    outbox = []

    class TestRelay:
        def __init__(self, host, port, *, timeout, context):
            assert (host, port) == ("relay.example.test", 465)
            assert timeout > 0 and context.check_hostname

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def send_message(self, message):
            outbox.append(message)

    monkeypatch.setattr("api.account_email.SMTP_SSL", TestRelay)
    return _store(None, db_path), outbox


def post(client, route, **body):
    return client.post(AUTH + route, headers=HEADERS, json=body)


def signup(client, email=EMAIL):
    response = post(client, "/signup", email=email, name="Alex", password=PASSWORD)
    assert response.status_code == 201, response.text


def login(client, password=PASSWORD):
    return post(client, "/login", email=EMAIL, password=password)


def link_token(message, purpose):
    link = next(line for line in message.get_content().splitlines() if line.startswith("https://"))
    url = urlsplit(link)
    assert url.netloc == "variant.example.test"
    assert url.path == "/" and not url.query
    fragment = parse_qs(url.fragment)
    assert fragment["account_action"] == [purpose]
    return fragment["token"][0]


def verify_signup(client, outbox):
    signup(client)
    token = link_token(outbox[-1], "verify")
    assert post(client, "/email/verify", token=token).status_code == 200


def test_verification_requires_the_correct_signed_in_account(recovery):
    _, outbox = recovery
    with TestClient(app) as alex, TestClient(app) as other:
        signup(alex)
        token = link_token(outbox[-1], "verify")
        assert alex.get(ME).json()["user"]["email_verified"] is False
        assert outbox[-1]["To"].addresses[0].addr_spec == EMAIL
        assert post(other, "/email/verify", token=token).status_code == 401
        signup(other, "another@example.test")
        assert post(other, "/email/verify", token=token).status_code == 400
        assert other.get(ME).json()["user"]["email_verified"] is False
        assert post(other, "/reset-password", token=token, password=NEW_PASSWORD).status_code == 400
        assert post(alex, "/email/resend").status_code == 202
        other_token = link_token(outbox[-1], "verify")
        assert post(alex, "/email/verify", token=token).status_code == 200
        assert alex.get(ME).json()["user"]["email_verified"] is True
        assert post(alex, "/email/verify", token=token).status_code == 400
        assert post(alex, "/email/verify", token=other_token).status_code == 400
        sent = len(outbox)
        assert post(alex, "/email/resend").status_code == 202
        assert len(outbox) == sent


def test_existing_user_can_enroll_and_forgot_response_is_generic(recovery, monkeypatch):
    _, outbox = recovery
    with TestClient(app) as alex, TestClient(app) as guest:
        with monkeypatch.context() as no_mail:
            no_mail.delenv("VARIANT_SMTP_HOST")
            signup(alex)
            assert alex.get(ME).json()["account_email_enabled"] is False
            assert post(guest, "/forgot-password", email=EMAIL).status_code == 503
        assert not outbox
        unverified = post(guest, "/forgot-password", email=EMAIL)
        missing = post(guest, "/forgot-password", email="missing@example.test")
        assert unverified.status_code == missing.status_code == 202
        assert unverified.json() == missing.json() == {"ok": True}
        assert not outbox
        assert post(alex, "/email/resend").status_code == 202
        assert post(alex, "/email/verify", token=link_token(outbox[-1], "verify")).status_code == 200
        assert post(guest, "/forgot-password", email=EMAIL.upper()).json() == unverified.json()
        assert len(outbox) == 2


def test_reset_rotates_password_and_revokes_sessions_and_other_links(recovery):
    db, outbox = recovery
    with TestClient(app) as alex, TestClient(app) as second, TestClient(app) as guest:
        verify_signup(alex, outbox)
        workspace = alex.get(ME).json()["workspaces"][0]["id"]
        assert login(second).status_code == 200
        assert post(guest, "/forgot-password", email=EMAIL).status_code == 202
        token = link_token(outbox[-1], "reset")
        assert post(guest, "/forgot-password", email=EMAIL).status_code == 202
        sibling = link_token(outbox[-1], "reset")
        with db._transaction() as conn:
            digests = [row["digest"] for row in db._execute(conn, "SELECT digest FROM variant_account_tokens")]
        assert set(digests) == {workspaces.digest(token), workspaces.digest(sibling)}
        assert token not in digests
        assert guest.post(AUTH + "/reset-password", json={"token": token, "password": NEW_PASSWORD}).status_code == 403
        invalid = post(guest, "/reset-password", token=token, password="too-short")
        assert invalid.status_code == 422
        assert token not in invalid.text and "too-short" not in invalid.text
        assert post(guest, "/reset-password", token=token, password=NEW_PASSWORD).status_code == 200
        assert outbox[-1]["Subject"] == "Your Variant password was changed"
        for client in (alex, second, guest):
            assert client.get(ME).status_code == 401
        for old_link in (token, sibling):
            assert post(guest, "/reset-password", token=old_link, password=PASSWORD).status_code == 400
        assert login(guest).status_code == 401
        assert login(guest, NEW_PASSWORD).status_code == 200
        assert guest.get(ME).json()["workspaces"][0]["id"] == workspace


def test_expiry_and_per_address_throttling(recovery, monkeypatch):
    _, outbox = recovery
    now = workspaces.now()
    with TestClient(app) as alex, TestClient(app) as guest:
        signup(alex)
        verification = link_token(outbox[-1], "verify")
        monkeypatch.setattr(workspaces, "now", lambda: now + workspaces.ACCOUNT_TOKEN_TTL["verify"])
        assert post(alex, "/email/verify", token=verification).status_code == 400
        assert post(alex, "/email/resend").status_code == 202
        assert post(alex, "/email/verify", token=link_token(outbox[-1], "verify")).status_code == 200
        sent = len(outbox)
        for _ in range(6):
            assert post(guest, "/forgot-password", email=EMAIL).status_code == 202
        assert len(outbox) - sent == 5
        reset = link_token(outbox[-1], "reset")
        monkeypatch.setattr(workspaces, "now", lambda: now + sum(workspaces.ACCOUNT_TOKEN_TTL.values()))
        assert post(guest, "/reset-password", token=reset, password=NEW_PASSWORD).status_code == 400
        assert login(guest).status_code == 200


def test_only_one_concurrent_reset_wins(recovery):
    db, outbox = recovery
    with TestClient(app) as alex:
        verify_signup(alex, outbox)
        assert post(alex, "/forgot-password", email=EMAIL).status_code == 202
        token = link_token(outbox[-1], "reset")

    def reset():
        try:
            db.reset_password(token, NEW_PASSWORD)
        except ValueError:
            return False
        return True

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(lambda _: reset(), range(2))) == [False, True]


def test_password_change_invalidates_outstanding_reset_links(recovery):
    _, outbox = recovery
    with TestClient(app) as alex:
        verify_signup(alex, outbox)
        assert post(alex, "/forgot-password", email=EMAIL).status_code == 202
        token = link_token(outbox[-1], "reset")
        assert post(alex, "/password", current=PASSWORD, new=NEW_PASSWORD).status_code == 200
        assert alex.get(ME).status_code == 200
        assert post(alex, "/reset-password", token=token, password=PASSWORD).status_code == 400


@pytest.mark.parametrize("origin", ["http://variant.example.test", "https://@variant.example.test",
                                   "https://variant.example.test/path", "https://variant.example.test?q=1"])
def test_mailer_requires_a_trusted_public_origin(recovery, monkeypatch, origin):
    monkeypatch.setenv("VARIANT_PUBLIC_URL", origin)
    assert get_mailer() is None


def test_resend_transport_uses_https_and_fixed_endpoint(recovery, monkeypatch):
    sent = []
    monkeypatch.setenv("VARIANT_RESEND_API_KEY", "test-only-key")

    class TestHTTPS:
        def __init__(self, host, timeout):
            assert host == "api.resend.com" and timeout > 0

        def request(self, method, path, body, headers):
            assert (method, path) == ("POST", "/emails")
            assert headers["Authorization"] == "Bearer test-only-key"
            sent.append(json.loads(body))

        def getresponse(self):
            return type("Response", (), {"status": 200})()

        def close(self):
            pass

    monkeypatch.setattr("api.account_email.HTTPSConnection", TestHTTPS)
    mailer = get_mailer()
    assert mailer is not None
    mailer.send_link(EMAIL, "reset", "synthetic-token")
    assert sent[0]["to"] == [EMAIL]
    assert "https://variant.example.test/#account_action=reset&token=synthetic-token" in sent[0]["text"]
