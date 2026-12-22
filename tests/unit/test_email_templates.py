"""Branded mail layout, sender parsing, link security and delivery failure tests."""
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit

import pytest

from api.services.account_email import get_mailer, sender_address
from api.services.email_templates import (
    account_link_email, invitation_email, password_changed_email, welcome_email,
)

ORIGIN = "https://variant.example.test"
TOKEN = "t" * 43


class Document(HTMLParser):
    def __init__(self, content):
        super().__init__()
        self.tags = []
        self.links = []
        self.link_labels = []
        self._link_text = None
        self.images = []
        self.feed(content)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append(tag)
        if tag == "a":
            self.links.append(attrs["href"])
            self._link_text = []
        if tag == "img":
            self.images.append(attrs)

    def handle_data(self, data):
        if self._link_text is not None:
            self._link_text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._link_text is not None:
            self.link_labels.append("".join(self._link_text))
            self._link_text = None


@pytest.mark.parametrize("content", [
    account_link_email(ORIGIN, "verify", TOKEN),
    account_link_email(ORIGIN, "reset", TOKEN),
    password_changed_email(ORIGIN),
    welcome_email(ORIGIN),
    invitation_email(ORIGIN, "viewer", TOKEN),
])
def test_brand_and_safe_email_markup(content):
    doc = Document(content.html)
    assert content.text and content.subject
    assert "variant." in content.html and "Arghyadip Pakhira" in content.html
    assert len(doc.images) == 1
    assert doc.images[0]["src"] == ORIGIN + "/variant-logo.png"
    assert doc.images[0]["alt"] == "Variant logo"
    portfolio = "https://arghyadevs.dev"
    assert doc.links.count(portfolio) == 1
    assert list(zip(doc.link_labels, doc.links)).count(("Arghyadip Pakhira", portfolio)) == 1
    assert f"Built by Arghyadip Pakhira ({portfolio})" in content.text
    action_links = [url for url in doc.links if url != portfolio]
    assert action_links and all(urlsplit(url).netloc == urlsplit(ORIGIN).netloc for url in action_links)
    assert not {"script", "form", "iframe"}.intersection(doc.tags)
    assert 'width="100%"' in content.html and "max-width:600px" in content.html
    assert "@media only screen and (max-width: 600px)" in content.html


@pytest.mark.parametrize("purpose,expiry", [("verify", "24 hours"), ("reset", "30 minutes")])
def test_account_link_same_in_both_parts_and_fragment_only(purpose, expiry):
    # Even an unexpected dynamic value must not break out of an HTML attribute.
    token = 'unsafe"&<test>?=!'
    content = account_link_email(ORIGIN, purpose, token)
    doc = Document(content.html)
    action = [url for url in doc.links if "#" in url]
    assert len(action) == 2 and action[0] == action[1]
    url = urlsplit(action[0])
    assert url.path == "/" and not url.query
    assert parse_qs(url.fragment) == {"account_action": [purpose], "token": [token]}
    assert action[0] in content.text
    assert token not in content.html
    assert expiry in content.text and expiry in content.html
    assert "once" in content.html


def test_templates_reject_unknown_actions_and_escape_invitation_code():
    with pytest.raises(ValueError):
        account_link_email(ORIGIN, "unsupported", TOKEN)
    with pytest.raises(ValueError):
        invitation_email(ORIGIN, "owner", TOKEN)
    code = '<img src="https://evil.example/steal">'
    content = invitation_email(ORIGIN, "viewer", code)
    assert code in content.text and code not in content.html
    assert len(Document(content.html).images) == 1
    assert "24 hours" in content.text
    assert all(TOKEN not in url for url in Document(content.html).links)


@pytest.mark.parametrize("value", ["accounts@example.test", "Variant <accounts@example.test>"])
def test_single_mailbox_sender_accepts_plain_or_friendly_from(value):
    address = sender_address(value)
    assert address.display_name == "Variant"
    assert address.addr_spec == "accounts@example.test"


@pytest.mark.parametrize("value", [
    "", "noreply", "Bad <a@example.test", "a@example.test,b@example.test",
    "group: a@example.test;", "a@example.test\r\nBcc: b@example.test",
])
def test_invalid_sender_rejected(value):
    with pytest.raises(ValueError):
        sender_address(value)


def test_provider_rejection_does_not_leak_recipient_key_or_token(monkeypatch, caplog):
    monkeypatch.setenv("VARIANT_PUBLIC_URL", ORIGIN)
    monkeypatch.setenv("VARIANT_EMAIL_FROM", "Variant <accounts@example.test>")
    monkeypatch.setenv("VARIANT_RESEND_API_KEY", "secret-test-key")

    class RejectingHTTPS:
        def __init__(self, host, timeout):
            assert host == "api.resend.com" and timeout > 0

        def request(self, *args):
            assert args[0:2] == ("POST", "/emails")

        def getresponse(self):
            return type("Response", (), {"status": 403})()

        def close(self):
            pass

    monkeypatch.setattr("api.services.account_email.HTTPSConnection", RejectingHTTPS)
    mailer = get_mailer()
    assert mailer is not None
    mailer.send_link("private@example.test", "reset", TOKEN)
    assert "Variant account email delivery failed" in caplog.text
    for secret in ("private@example.test", "secret-test-key", TOKEN):
        assert secret not in caplog.text
