"""Send branded transactional account email using the configured provider."""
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

from api.services.email_templates import (
    EmailContent, account_link_email, invitation_email, password_changed_email, welcome_email,
)
from api.services.public_url import public_origin
from database.workspaces import WorkspaceStore

logger = logging.getLogger(__name__)


def sender_address(value: str) -> Address:
    """Allow one plain mailbox or a display-name mailbox, with no header injection."""
    if not value or "\r" in value or "\n" in value:
        raise ValueError("Invalid sender")
    message = EmailMessage()
    message["From"] = value
    header = message["From"]
    if (header.defects or len(header.addresses) != 1
            or any(group.display_name is not None for group in header.groups)):
        raise ValueError("Sender must be one mailbox")
    address = header.addresses[0]
    if not address.username or not address.domain:
        raise ValueError("Sender must include a domain")
    return Address(display_name=address.display_name or "Variant", addr_spec=address.addr_spec)


@dataclass(frozen=True)
class AccountMailer:
    origin: str
    sender: Address
    host: str = ""
    port: int = 465
    username: str = ""
    password: str = field(default="", repr=False)
    resend_api_key: str = field(default="", repr=False)

    def send(self, recipient: str, content: EmailContent) -> None:
        try:
            address = Address(addr_spec=recipient)
            if not address.username or not address.domain:
                raise ValueError("Invalid recipient")
            if self.resend_api_key:
                self._send_resend(address, content)
            else:
                self._send_smtp(address, content)
        except (OSError, SMTPException, HTTPClientError, HeaderParseError, ValueError):
            # Never log provider diagnostics; they may include addresses or tokens.
            logger.warning("Variant account email delivery failed")

    def _send_smtp(self, recipient: Address, content: EmailContent) -> None:
        message = EmailMessage()
        message["From"] = self.sender
        message["To"] = recipient
        message["Subject"] = content.subject
        message.set_content(content.text)
        message.add_alternative(content.html, subtype="html")
        with SMTP_SSL(self.host, self.port, timeout=5, context=create_default_context()) as smtp:
            if self.username:
                smtp.login(self.username, self.password)
            smtp.send_message(message)

    def _send_resend(self, recipient: Address, content: EmailContent) -> None:
        payload = json.dumps({
            "from": str(self.sender), "to": [str(recipient)], "subject": content.subject,
            "text": content.text, "html": content.html,
        })
        headers = {"Authorization": "Bearer " + self.resend_api_key, "Content-Type": "application/json"}
        with closing(HTTPSConnection("api.resend.com", timeout=5)) as conn:
            conn.request("POST", "/emails", payload, headers)
            if not 200 <= conn.getresponse().status < 300:
                raise HTTPClientError("Account email rejected")

    def send_link(self, recipient: str, purpose: str, token: str) -> None:
        self.send(recipient, account_link_email(self.origin, purpose, token))

    def send_password_changed(self, recipient: str) -> None:
        self.send(recipient, password_changed_email(self.origin))

    def send_welcome(self, recipient: str) -> None:
        self.send(recipient, welcome_email(self.origin))

    def send_invitation(self, recipient: str, role: str, code: str) -> None:
        self.send(recipient, invitation_email(self.origin, role, code))


def get_mailer() -> AccountMailer | None:
    """Enable account email only with a valid, explicit public origin and sender."""
    origin = public_origin()
    host = os.getenv("VARIANT_SMTP_HOST", "").strip()
    sender = os.getenv("VARIANT_EMAIL_FROM", "").strip()
    api_key = os.getenv("VARIANT_RESEND_API_KEY", "").strip()
    username = os.getenv("VARIANT_SMTP_USER", "")
    password = os.getenv("VARIANT_SMTP_PASSWORD", "")
    if not (origin and sender):
        return None
    try:
        from_address = sender_address(sender)
        if api_key:
            return AccountMailer(origin, from_address, resend_api_key=api_key)
        port = int(os.getenv("VARIANT_SMTP_PORT", "465"))
        if host and bool(username) == bool(password) and 0 < port <= 65535:
            return AccountMailer(origin, from_address, host, port, username, password)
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
