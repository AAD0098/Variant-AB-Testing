"""Google OpenID Connect authorization code flow for Variant accounts."""
from base64 import urlsafe_b64encode
from dataclasses import dataclass, field
from hashlib import sha256
import os
from secrets import compare_digest
from urllib.parse import urlencode

from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token
import requests

from api.services.public_url import public_origin

CALLBACK_PATH = "/api/v2/auth/google/callback"
_AUTHORIZE = "https://accounts.google.com/o/oauth2/v2/auth"
_TOKEN = "https://oauth2.googleapis.com/token"


class GoogleSignInError(ValueError):
    """Google returned an unusable authorization response or identity."""


@dataclass(frozen=True)
class GoogleIdentity:
    subject: str
    email: str
    name: str


@dataclass(frozen=True)
class GoogleSettings:
    origin: str
    client_id: str
    client_secret: str = field(repr=False)

    @property
    def redirect_uri(self) -> str:
        return self.origin + CALLBACK_PATH

    @property
    def secure_cookie(self) -> bool:
        return self.origin.startswith("https://")

    def authorization_url(self, state: str, nonce: str, verifier: str) -> str:
        challenge = urlsafe_b64encode(sha256(verifier.encode("ascii")).digest()).decode("ascii").rstrip("=")
        return _AUTHORIZE + "?" + urlencode({
            "client_id": self.client_id, "redirect_uri": self.redirect_uri, "response_type": "code",
            "scope": "openid email profile", "state": state, "nonce": nonce, "prompt": "select_account",
            "code_challenge": challenge, "code_challenge_method": "S256",
        })

    def exchange(self, code: str, verifier: str, nonce: str) -> GoogleIdentity:
        try:
            with requests.Session() as session:
                response = session.post(_TOKEN, data={
                    "grant_type": "authorization_code", "client_id": self.client_id,
                    "client_secret": self.client_secret, "redirect_uri": self.redirect_uri,
                    "code": code, "code_verifier": verifier,
                }, timeout=5, allow_redirects=False)
                if response.status_code != 200:
                    raise GoogleSignInError
                payload = response.json()
                token = payload.get("id_token") if isinstance(payload, dict) else None
                if not isinstance(token, str) or not token:
                    raise GoogleSignInError

                transport = GoogleRequest(session=session)

                def fetch_certificates(url, method="GET", **kwargs):
                    return transport(url, method=method, timeout=5, allow_redirects=False)

                claims = id_token.verify_oauth2_token(token, fetch_certificates, audience=self.client_id)
        except (GoogleAuthError, ValueError, TypeError, requests.RequestException):
            # Provider diagnostics can include codes, tokens or credentials.
            raise GoogleSignInError("Google sign-in could not be verified") from None
        token_nonce = claims.get("nonce")
        subject = claims.get("sub")
        email = claims.get("email")
        verified = claims.get("email_verified")
        if (not isinstance(token_nonce, str) or not compare_digest(token_nonce.encode(), nonce.encode())
                or claims.get("azp", self.client_id) != self.client_id
                or not isinstance(subject, str) or not subject.isascii() or not subject.isprintable()
                or not 1 <= len(subject) <= 255 or not isinstance(email, str) or not email.isprintable()
                or (verified is not True and verified != "true")):
            raise GoogleSignInError("Google sign-in could not be verified")
        name = claims.get("name")
        label = "".join(char for char in name if char.isprintable()).strip()[:80] if isinstance(name, str) else ""
        return GoogleIdentity(subject, email, label or "Google user")


def google_settings() -> GoogleSettings | None:
    origin = public_origin()
    client_id = os.getenv("VARIANT_GOOGLE_CLIENT_ID", "").strip()
    secret = os.getenv("VARIANT_GOOGLE_CLIENT_SECRET", "").strip()
    if origin and client_id and secret:
        return GoogleSettings(origin, client_id, secret)
    return None
