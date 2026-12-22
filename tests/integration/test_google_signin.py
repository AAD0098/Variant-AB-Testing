"""Exercise Google callbacks with a simulated provider and real ID-token verification."""
from base64 import urlsafe_b64encode
from hashlib import sha256
import json
from time import time
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from google.auth import crypt, jwt
import pytest

from api.main import app
from database import workspaces

ORIGIN = "https://variant.example.test"
CLIENT_ID = "variant-test.apps.googleusercontent.com"
CLIENT_SECRET = "test-client-secret"
AUTH = "/api/v2/auth"
GOOGLE = AUTH + "/google"
CALLBACK = GOOGLE + "/callback"
ME = "/api/v2/me"
COOKIE = "__Host-variant_google_flow"
HEADERS = {"X-Variant-Request": "1", "Origin": ORIGIN}
EMAIL = "alex@example.test"
PASSWORD = "initial-password"


@pytest.fixture(scope="module")
def signing_keys():
    keys = []
    for _ in range(2):
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        private = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                    serialization.NoEncryption())
        public = key.public_key().public_bytes(serialization.Encoding.PEM,
                                               serialization.PublicFormat.SubjectPublicKeyInfo)
        keys.append((crypt.RSASigner.from_string(private, key_id="test-key"), public.decode()))
    return keys


@pytest.fixture
def provider(tmp_path, monkeypatch, signing_keys):
    for var in ("DATABASE_URL", "POSTGRES_URL", "VERCEL", "AB_REQUIRE_POSTGRES", "VARIANT_EMAIL_FROM"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("AB_TEST_SQLITE_PATH", str(tmp_path / "google.sqlite3"))
    monkeypatch.setenv("VARIANT_PUBLIC_URL", ORIGIN)
    monkeypatch.setenv("VARIANT_GOOGLE_CLIENT_ID", CLIENT_ID)
    monkeypatch.setenv("VARIANT_GOOGLE_CLIENT_SECRET", CLIENT_SECRET)
    signer, key = signing_keys[0]
    not_google_signer, _ = signing_keys[1]
    fake = SimpleNamespace(exchanges=[], claims={}, wrong_signature=False)

    class GoogleTransport:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def close(self):
            pass

        def post(self, url, *, data, timeout, allow_redirects):
            assert url == "https://oauth2.googleapis.com/token"
            assert timeout > 0 and not allow_redirects
            assert data["code"] == "one-provider-code"
            assert data["client_secret"] == CLIENT_SECRET
            assert data["client_id"] == CLIENT_ID
            assert data["redirect_uri"] == ORIGIN + CALLBACK
            fake.exchanges.append(data["code_verifier"])
            token = jwt.encode(not_google_signer if fake.wrong_signature else signer, fake.claims).decode()
            return SimpleNamespace(status_code=200, json=lambda: {"id_token": token, "access_token": "unused"})

        def request(self, method, url, **kwargs):
            assert method == "GET"
            assert url == "https://www.googleapis.com/oauth2/v1/certs"
            assert kwargs["timeout"] > 0 and not kwargs["allow_redirects"]
            return SimpleNamespace(status_code=200, content=json.dumps({"test-key": key}).encode(), headers={})

    monkeypatch.setattr("api.services.google_signin.requests.Session", GoogleTransport)
    return fake


def client():
    return TestClient(app, base_url=ORIGIN, follow_redirects=False)


def start(browser, provider, *, link=False, subject="google-alex", email=EMAIL, **claim_overrides):
    response = browser.post(GOOGLE + ("/link" if link else "/start"), headers=HEADERS,
                            json={"password": PASSWORD} if link else None)
    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "no-store"
    cookie = response.headers["set-cookie"]
    assert COOKIE in cookie and "HttpOnly" in cookie and "Secure" in cookie and "SameSite=lax" in cookie
    authorization = urlsplit(response.json()["authorization_url"])
    assert authorization.scheme == "https" and authorization.netloc == "accounts.google.com"
    assert authorization.path == "/o/oauth2/v2/auth"
    query = {key: values[0] for key, values in parse_qs(authorization.query).items()}
    assert query["redirect_uri"] == ORIGIN + CALLBACK
    assert query["scope"] == "openid email profile"
    assert query["response_type"] == "code" and query["prompt"] == "select_account"
    verifier = browser.cookies.get(COOKIE)
    assert query["code_challenge_method"] == "S256"
    assert query["code_challenge"] == urlsafe_b64encode(sha256(verifier.encode()).digest()).decode().rstrip("=")
    assert query["state"] != verifier and query["nonce"] != verifier
    assert CLIENT_SECRET not in response.text
    stamp = int(time())
    provider.claims = {
        "iss": "https://accounts.google.com", "aud": CLIENT_ID, "iat": stamp, "exp": stamp + 300,
        "sub": subject, "email": email, "email_verified": True, "name": "Alex Google",
        "nonce": query["nonce"], **claim_overrides,
    }
    return query["state"], verifier


def callback(browser, state, expected, **kwargs):
    data = {"state": state, "code": "one-provider-code", **kwargs}
    response = browser.get(CALLBACK, params=data)
    assert response.status_code == 303, response.text
    assert response.headers["location"] == "/#google=" + expected
    assert response.headers["referrer-policy"] == "no-referrer"
    assert response.headers["cache-control"] == "no-store"
    return response


def signup(browser, email=EMAIL):
    response = browser.post(AUTH + "/signup", headers=HEADERS,
                            json={"email": email, "name": "Alex Variant", "password": PASSWORD})
    assert response.status_code == 201, response.text
    return browser.get(ME).json()


def login(browser, email=EMAIL):
    return browser.post(AUTH + "/login", headers=HEADERS, json={"email": email, "password": PASSWORD})


def logout(browser):
    assert browser.post(AUTH + "/logout", headers=HEADERS).status_code == 200


def test_google_signup_and_repeat_signin_follow_subject(provider):
    with client() as browser:
        assert browser.get(AUTH + "/options").json() == {"google_enabled": True}
        state, verifier = start(browser, provider)
        response = callback(browser, state, "signed-in")
        assert provider.exchanges == [verifier]
        assert "__Host-variant_session=" in response.headers["set-cookie"]
        assert browser.cookies.get(COOKIE) is None
        me = browser.get(ME).json()
        assert me["user"]["google_linked"] and not me["user"]["password_enabled"]
        assert not me["user"]["email_verified"]  # Variant's email recovery credentials are separate.
        logout(browser)
        assert login(browser).status_code == 401
        state, _ = start(browser, provider, email="alex-changed@example.test")
        callback(browser, state, "signed-in")
        again = browser.get(ME).json()
        assert again["user"]["id"] == me["user"]["id"]
        assert again["user"]["email"] == EMAIL
        assert again["workspaces"] == me["workspaces"]


def test_matching_email_requires_explicit_link_and_preserves_workspace(provider):
    with client() as existing, client() as guest:
        account = signup(existing)
        state, _ = start(guest, provider)
        callback(guest, state, "existing")
        assert guest.get(ME).status_code == 401
        assert not existing.get(ME).json()["user"]["google_linked"]
        assert guest.post(GOOGLE + "/link", headers=HEADERS, json={"password": PASSWORD}).status_code == 401
        assert existing.post(GOOGLE + "/link", headers=HEADERS, json={"password": "wrong"}).status_code == 400

        state, _ = start(existing, provider, link=True)
        assert not existing.get(ME).json()["user"]["google_linked"]
        callback(existing, state, "linked")
        linked = existing.get(ME).json()
        assert linked["user"]["google_linked"] and linked["user"]["password_enabled"]
        assert linked["user"]["id"] == account["user"]["id"]
        assert linked["workspaces"] == account["workspaces"]

        logout(existing)
        assert login(existing).status_code == 200
        state, _ = start(guest, provider)
        callback(guest, state, "signed-in")
        assert guest.get(ME).json() == existing.get(ME).json()


def test_google_identity_cannot_move_to_another_variant_account(provider):
    with client() as first, client() as second:
        owner = signup(first)
        signup(second, "other@example.test")
        state, _ = start(first, provider, link=True)
        callback(first, state, "linked")
        state, _ = start(second, provider, link=True)
        callback(second, state, "link-conflict")
        assert not second.get(ME).json()["user"]["google_linked"]
        logout(first)
        state, _ = start(first, provider)
        callback(first, state, "signed-in")
        assert first.get(ME).json()["user"]["id"] == owner["user"]["id"]


def test_flow_requires_its_starting_browser_and_can_be_used_once(provider):
    with client() as browser, client() as other:
        state, verifier = start(browser, provider)
        callback(other, state, "invalid")
        callback(browser, "A" * 43, "invalid")
        assert not provider.exchanges
        callback(browser, state, "signed-in")
        browser.cookies.set(COOKIE, verifier)
        callback(browser, state, "invalid")
        assert provider.exchanges == [verifier]


def test_link_requires_the_same_active_variant_session(provider):
    with client() as browser:
        signup(browser)
        state, _ = start(browser, provider, link=True)
        logout(browser)
        assert login(browser).status_code == 200
        callback(browser, state, "invalid")
        assert not provider.exchanges
        assert not browser.get(ME).json()["user"]["google_linked"]


def test_expired_and_cancelled_states_do_not_reach_google(provider, monkeypatch):
    tick = workspaces.now()
    monkeypatch.setattr(workspaces, "now", lambda: tick)
    with client() as browser:
        state, _ = start(browser, provider)
        tick += workspaces.GOOGLE_FLOW_TTL
        callback(browser, state, "invalid")
        state, verifier = start(browser, provider)
        callback(browser, state, "cancelled", error="access_denied")
        browser.cookies.set(COOKIE, verifier)
        callback(browser, state, "invalid")
        assert not provider.exchanges


@pytest.mark.parametrize("overrides", [{"aud": "wrong-client"}, {"iss": "https://wrong.example.test"},
                                       {"exp": 1}, {"nonce": "wrong-nonce"}, {"email_verified": False},
                                       {"email_verified": 1}, {"azp": "wrong-client"}])
def test_callback_rejects_ineligible_google_claims(provider, overrides):
    with client() as browser:
        state, _ = start(browser, provider, **overrides)
        callback(browser, state, "invalid")
        assert browser.get(ME).status_code == 401


def test_callback_rejects_invalid_google_signature(provider):
    with client() as browser:
        state, _ = start(browser, provider)
        provider.wrong_signature = True
        callback(browser, state, "invalid")
        assert browser.get(ME).status_code == 401


def test_start_requires_same_origin_and_can_be_disabled(provider, monkeypatch):
    with client() as browser:
        assert browser.post(GOOGLE + "/start", headers={"Origin": ORIGIN}).status_code == 403
        assert browser.post(GOOGLE + "/start", headers={**HEADERS, "Origin": "https://other.example.test"}).status_code == 403
        monkeypatch.delenv("VARIANT_GOOGLE_CLIENT_SECRET")
        assert browser.get(AUTH + "/options").json() == {"google_enabled": False}
        assert browser.post(GOOGLE + "/start", headers=HEADERS).status_code == 503
        signup(browser)
        logout(browser)
        assert login(browser).status_code == 200


def test_google_welcome_is_queued_only_for_new_account(provider, monkeypatch):
    sent = []
    fake_mailer = SimpleNamespace(send_welcome=lambda email: sent.append(email))
    monkeypatch.setattr("api.routes.google.get_mailer", lambda: fake_mailer)
    with client() as browser:
        state, _ = start(browser, provider)
        callback(browser, state, "signed-in")
        assert sent == [EMAIL]
        logout(browser)
        state, _ = start(browser, provider)
        callback(browser, state, "signed-in")
        assert sent == [EMAIL]
