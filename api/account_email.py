"""Compatibility imports; implementation lives in api.services."""
from api.services.account_email import (
    AccountMailer, deliver_account_link, get_mailer, sender_address,
)
