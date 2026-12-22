"""Account recovery and verification with real storage and a test mail relay."""
from concurrent.futures import ThreadPoolExecutor
import json
from urllib.parse import parse_qs, urlsplit

from fastapi.testclient import TestClient
import pytest

from api.services.account_email import get_mailer
from api.main import app
from api.dependencies.workspaces import _store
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

    monkeypatch.setattr("api.services.account_email.SMTP_SSL", TestRelay)
    return _store(None, db_path), outbox


def post(client, route, **body):
    return client.post(AUTH + route, headers=HEADERS, json=body)


def signup(client, email=EMAIL):
    response = post(client, "/signup", email=email, name="Alex", password=PASSWORD)
    assert response.status_code == 201, response.text


def login(client, password=PASSWORD):
    return post(client, "/login", email=EMAIL, password=password)


def link_token(message, purpose):
    link = next(line for line in message.get_body(preferencelist=("plain",)).get_content().splitlines() if line.startswith("https://"))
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
        assert outbox[-1].get_content_type() == "multipart/alternative"
        assert outbox[-1].get_body(("html",)).get_content().count("variant-logo.png") == 1
        assert post(other, "/email/verify", token=token).status_code == 401
        signup(other, "another@example.test")
        assert post(other, "/email/verify", token=token).status_code == 400
        assert other.get(ME).json()["user"]["email_verified"] is False
        assert post(other, "/reset-password", token=token, password=NEW_PASSWORD).status_code == 400
        assert post(alex, "/email/resend").status_code == 202
        other_token = link_token(outbox[-1], "verify")
        assert post(alex, "/email/verify", token=token).status_code == 200
        assert alex.get(ME).json()["user"]["email_verified"] is True
        assert outbox[-1]["Subject"] == "Welcome to Variant"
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
        assert len(outbox) == 3  # verification, welcome, reset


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
    stamp = workspaces.now()
    monkeypatch.setattr(workspaces, "now", lambda: stamp)
    with TestClient(app) as alex, TestClient(app) as guest:
        signup(alex)
        verification = link_token(outbox[-1], "verify")
        stamp += workspaces.ACCOUNT_TOKEN_TTL["verify"]
        assert post(alex, "/email/verify", token=verification).status_code == 400
        assert post(alex, "/email/resend").status_code == 202
        assert post(alex, "/email/verify", token=link_token(outbox[-1], "verify")).status_code == 200
        sent = len(outbox)
        for _ in range(6):
            assert post(guest, "/forgot-password", email=EMAIL).status_code == 202
        assert len(outbox) - sent == 5
        reset = link_token(outbox[-1], "reset")
        stamp += workspaces.ACCOUNT_TOKEN_TTL["reset"]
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
        assert outbox[-1]["Subject"] == "Your Variant password was changed"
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

    monkeypatch.setattr("api.services.account_email.HTTPSConnection", TestHTTPS)
    mailer = get_mailer()
    assert mailer is not None
    mailer.send_link(EMAIL, "reset", "synthetic-token")
    assert sent[0]["to"] == [EMAIL]
    assert "https://variant.example.test/#account_action=reset&token=synthetic-token" in sent[0]["text"]
    assert "https://variant.example.test/#account_action=reset&amp;token=synthetic-token" in sent[0]["html"]
    assert "https://variant.example.test/variant-logo.png" in sent[0]["html"]
    assert "test-only-key" not in json.dumps(sent[0])
    assert sent[0]["from"] == "Variant <accounts@example.test>"


def test_email_invitation_is_optional_verified_owner_only_and_rate_limited(recovery):
    _, outbox = recovery
    with TestClient(app) as alex, TestClient(app) as guest:
        signup(alex)
        wid = alex.get(ME).json()["workspaces"][0]["id"]
        headers = {**HEADERS, "X-Workspace-ID": wid}
        url = "/api/v2/invites"
        email = "teammate@example.test"
        sent = len(outbox)
        assert alex.post(url, headers=headers, json={"role": "viewer", "email": email}).status_code == 403
        assert alex.post(url, headers=headers, json={"role": "viewer"}).status_code == 201
        assert len(outbox) == sent
        assert post(alex, "/email/verify", token=link_token(outbox[-1], "verify")).status_code == 200
        sent = len(outbox)
        assert alex.post(url, headers=headers, json={"email": "bad@example.test,other@example.test"}).status_code == 422
        assert len(outbox) == sent
        r = alex.post(url, headers=headers, json={"role": "viewer", "email": email})
        assert r.status_code == 201
        invitation = r.json()["code"]
        assert outbox[-1]["To"].addresses[0].addr_spec == email
        assert outbox[-1]["Subject"] == "You have been invited to a Variant workspace"
        assert invitation in outbox[-1].get_body(("plain",)).get_content()
        assert invitation in outbox[-1].get_body(("html",)).get_content()
        signup(guest, email)
        joined = guest.post("/api/v2/workspaces/join", headers=HEADERS, json={"code": invitation})
        assert joined.status_code == 200
        assert guest.post("/api/v2/workspaces/join", headers=HEADERS, json={"code": invitation}).status_code == 400
        assert guest.post(url, headers=headers, json={"email": email}).status_code == 403
        for _ in range(2):
            assert alex.post(url, headers=headers, json={"email": email}).status_code == 201
        sent = len(outbox)
        assert alex.post(url, headers=headers, json={"email": email}).status_code == 429
        assert len(outbox) == sent


def test_resend_full_account_flow_with_no_real_delivery(recovery, monkeypatch):
    _, smtp_outbox = recovery
    sent = []
    monkeypatch.setenv("VARIANT_RESEND_API_KEY", "test-only-key")
    monkeypatch.setenv("VARIANT_EMAIL_FROM", "Variant <accounts@example.test>")

    class TestHTTPS:
        def __init__(self, host, timeout):
            assert host == "api.resend.com"

        def request(self, method, path, body, headers):
            assert (method, path) == ("POST", "/emails")
            sent.append(json.loads(body))

        def getresponse(self):
            return type("Response", (), {"status": 200})()

        def close(self):
            pass

    monkeypatch.setattr("api.services.account_email.HTTPSConnection", TestHTTPS)
    def token_from_message(purpose):
        text = sent[-1]["text"]
        url = urlsplit(next(line for line in text.splitlines() if line.startswith("https://")))
        fragment = parse_qs(url.fragment)
        assert fragment["account_action"] == [purpose]
        assert fragment["token"][0] in sent[-1]["html"]
        assert "variant-logo.png" in sent[-1]["html"]
        return fragment["token"][0]

    with TestClient(app) as account, TestClient(app) as guest:
        signup(account)
        assert sent[-1]["subject"] == "Verify your email for Variant"
        assert post(account, "/email/verify", token=token_from_message("verify")).status_code == 200
        assert sent[-1]["subject"] == "Welcome to Variant"
        assert post(guest, "/forgot-password", email=EMAIL).status_code == 202
        reset = token_from_message("reset")
        assert post(guest, "/reset-password", token=reset, password=NEW_PASSWORD).status_code == 200
        assert sent[-1]["subject"] == "Your Variant password was changed"
        assert login(guest, NEW_PASSWORD).status_code == 200
        assert len(sent) == 4 and not smtp_outbox
