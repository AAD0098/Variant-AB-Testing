"""Compatibility imports; implementation lives in api.services."""
from api.services.email_templates import (
    AUTHOR_PORTFOLIO, EmailContent, render_email, account_link_email, password_changed_email, welcome_email, invitation_email,
)
