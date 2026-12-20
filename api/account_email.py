"""Send transactional account email using a deployment's configured provider."""
from contextlib import closing
from dataclasses import dataclass, field
from email.errors import HeaderParseError
from email.headerregistry import Address
from email.message import EmailMessage
from http.client import HTTPSConnection, HTTPException as HTTPClientError
import json
import logging
import os
from smtplib import SMTPException, SMTP_SSL
from ssl import create_default_context
from urllib.parse import urlencode, urlsplit

from database.workspaces import WorkspaceStore

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AccountMailer:
    origin: str
    sender: Address
    host: str = ""
    port: int = 465
    username: str = ""
    password: str = field(default="", repr=False)
    resend_api_key: str = field(default="", repr=False)

    def send(self, recipient: str, subject: str, body: str) -> None:
        try:
            address = Address(addr_spec=recipient)
            if self.resend_api_key:
                self._send_resend(address, subject, body)
            else:
                self._send_smtp(address, subject, body)
        except (OSError, SMTPException, HTTPClientError, HeaderParseError, ValueError):
            # Provider diagnostics can include recipient addresses and message content.
            logger.warning("Variant account email delivery failed")

    def _send_smtp(self, recipient: Address, subject: str, body: str) -> None:
        message = EmailMessage()
        message["From"] = self.sender
        message["To"] = recipient
        message["Subject"] = subject
        message.set_content(body)
        with SMTP_SSL(self.host, self.port, timeout=5, context=create_default_context()) as smtp:
            if self.username:
                smtp.login(self.username, self.password)
            smtp.send_message(message)

    def _send_resend(self, recipient: Address, subject: str, body: str) -> None:
        payload = json.dumps({"from": str(self.sender), "to": [str(recipient)], "subject": subject, "text": body})
        headers = {"Authorization": "Bearer " + self.resend_api_key, "Content-Type": "application/json"}
        with closing(HTTPSConnection("api.resend.com", timeout=5)) as conn:
            conn.request("POST", "/emails", payload, headers)
            if not 200 <= conn.getresponse().status < 300:
                raise HTTPClientError("Account email rejected")

    def send_link(self, recipient: str, purpose: str, token: str) -> None:
        action = "Verify your email" if purpose == "verify" else "Reset your password"
        # A fragment keeps the credential out of HTTP request URLs and access logs.
        link = self.origin + "/#" + urlencode({"account_action": purpose, "token": token})
        self.send(recipient, action + " for Variant",
                  f"{action} using this link:\n\n{link}\n\nIf you did not request this, you can ignore this email.")


def get_mailer() -> AccountMailer | None:
    """Enable account email only with a valid, explicit public origin and sender."""
    origin = os.getenv("VARIANT_PUBLIC_URL", "").strip()
    host = os.getenv("VARIANT_SMTP_HOST", "").strip()
    sender = os.getenv("VARIANT_EMAIL_FROM", "").strip()
    api_key = os.getenv("VARIANT_RESEND_API_KEY", "").strip()
    username = os.getenv("VARIANT_SMTP_USER", "")
    password = os.getenv("VARIANT_SMTP_PASSWORD", "")
    if not (origin and sender):
        return None
    try:
        url = urlsplit(origin)
        if url.port == 0:
            return None
        local = url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1", "::1"}
        if (not url.hostname or (url.scheme != "https" and not local)
                or url.username is not None or url.password is not None
                or url.path not in {"", "/"} or url.query or url.fragment
                or any(char.isspace() or char in "\\?#" for char in origin)):
            return None
        public_origin = f"{url.scheme}://{url.netloc}"
        from_address = Address(addr_spec=sender)
        if api_key:
            return AccountMailer(public_origin, from_address, resend_api_key=api_key)
        port = int(os.getenv("VARIANT_SMTP_PORT", "465"))
        if host and bool(username) == bool(password) and 0 < port <= 65535:
            return AccountMailer(public_origin, from_address, host, port, username, password)
    except (HeaderParseError, ValueError):
        return None
    return None


def deliver_account_link(db: WorkspaceStore, mailer: AccountMailer, email: str, purpose: str) -> None:
    try:
        token = db.issue_account_token(email, purpose)
        if token:
            mailer.send_link(email, purpose, token)
    except Exception:
        # Background errors must not expose credentials or change the accepted response.
        logger.error("Variant account email could not be prepared")
