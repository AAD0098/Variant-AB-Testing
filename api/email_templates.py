"""Reusable, dependency-free Variant transactional email layouts.

Email clients have limited CSS support: use inline styles and presentation
tables, with a fluid width and optional mobile enhancements. All dynamic
content is escaped; callers construct links from the configured public origin.
"""
from dataclasses import dataclass
from html import escape
from urllib.parse import urlencode

AUTHOR_PORTFOLIO = "https://arghyadevs.dev"


@dataclass(frozen=True)
class EmailContent:
    subject: str
    text: str
    html: str


def render_email(
    origin: str, *, subject: str, eyebrow: str, heading: str,
    paragraphs: tuple[str, ...], button: str, url: str,
    note: str, fallback: bool = False, code: str | None = None,
) -> EmailContent:
    """Render matching text and HTML alternatives with a real CTA."""
    brand_url = origin + "/"
    safe_url, safe_brand = escape(url, quote=True), escape(brand_url, quote=True)
    logo = escape(origin + "/variant-logo.png", quote=True)
    paragraphs_html = "".join(
        f'<p style="margin:0 0 16px;color:#e0e2ed;font-size:16px;line-height:1.6;">{escape(p)}</p>'
        for p in paragraphs
    )
    code_html = (
        '<p style="margin:20px 0 0;font-size:12px;letter-spacing:1px;color:#c4b5fd;">INVITATION CODE</p>'
        f'<p style="margin:8px 0 20px;padding:16px;background:#131425;border:1px solid #514a78;border-radius:8px;'
        f'font-family:Consolas,monospace;font-size:15px;color:#ffffff;overflow-wrap:anywhere;word-break:break-all;">{escape(code)}</p>'
        if code is not None else ""
    )
    fallback_html = (
        '<p style="margin:24px 0 0;color:#aeb2c8;font-size:13px;line-height:1.6;">'
        'If the button does not work, copy this address into your browser:</p>'
        f'<p style="margin:8px 0 0;font-size:13px;line-height:1.5;overflow-wrap:anywhere;word-break:break-all;">'
        f'<a href="{safe_url}" style="color:#c4b5fd;text-decoration:underline;">{safe_url}</a></p>'
        if fallback else ""
    )
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark">
<title>{escape(subject)}</title>
<style>
@media only screen and (max-width: 600px) {{
  .outer-padding {{ padding: 16px 10px !important; }}
  .content-padding {{ padding: 24px 20px !important; }}
  .email-heading {{ font-size: 26px !important; }}
  .action-table {{ width: 100% !important; }}
}}
</style>
</head>
<body style="margin:0;padding:0;background:#0c0e18;color:#ffffff;font-family:Arial,Helvetica,sans-serif;">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" bgcolor="#0c0e18" style="width:100%;background:#0c0e18;">
<tr><td class="outer-padding" align="center" style="padding:38px 16px;">
<!--[if mso]><table role="presentation" width="600" align="center" cellpadding="0" cellspacing="0"><tr><td><![endif]-->
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" bgcolor="#151827" style="width:100%;max-width:600px;background:#151827;border:1px solid #30334a;border-radius:18px;">
<tr><td height="5" bgcolor="#9f8af9" style="height:5px;font-size:0;line-height:0;border-radius:18px 18px 0 0;">&nbsp;</td></tr>
<tr><td class="content-padding" style="padding:30px 36px 24px;">
<table role="presentation" cellspacing="0" cellpadding="0" border="0"><tr>
<td valign="middle"><img src="{logo}" width="48" height="48" alt="Variant logo" style="display:block;width:48px;height:48px;border:0;border-radius:10px;color:#c4b5fd;"></td>
<td valign="middle" style="padding-left:12px;"><span style="font-size:25px;font-weight:bold;color:#ffffff;">variant<span style="color:#a78bfa;">.</span></span><br><span style="font-size:10px;letter-spacing:1.7px;color:#c4b5fd;">EXPERIMENTATION LAB</span></td>
</tr></table>
</td></tr>
<tr><td class="content-padding" style="padding:29px 36px 34px;border-top:1px solid #30334a;">
<p style="margin:0 0 12px;color:#c4b5fd;font-size:11px;font-weight:bold;letter-spacing:2px;">{escape(eyebrow)}</p>
<h1 class="email-heading" style="margin:0 0 20px;font-size:32px;line-height:1.2;letter-spacing:-0.6px;color:#ffffff;">{escape(heading)}</h1>
{paragraphs_html}
{code_html}
<table class="action-table" role="presentation" cellspacing="0" cellpadding="0" border="0" style="margin:26px 0 0;">
<tr><td align="center" bgcolor="#6845cf" style="background:#6845cf;border-radius:9px;mso-padding-alt:15px 24px;">
<a href="{safe_url}" style="display:block;padding:15px 24px;font-size:16px;line-height:20px;font-weight:bold;color:#ffffff;text-decoration:none;border-radius:9px;mso-padding-alt:0;">{escape(button)}</a></td></tr></table>
{fallback_html}
<p style="margin:26px 0 0;padding:16px 0 0;border-top:1px solid #30334a;color:#b9bdd2;font-size:13px;line-height:1.65;">{escape(note)}</p>
</td></tr>
<tr><td class="content-padding" bgcolor="#111421" style="padding:24px 36px;border-top:1px solid #30334a;border-radius:0 0 18px 18px;">
<p style="margin:0 0 8px;color:#e9e6ff;font-weight:bold;font-size:13px;">Measure what matters.</p>
<p style="margin:0 0 5px;color:#aeb2c8;font-size:12px;line-height:1.6;">Variant &middot; Open-source A/B experimentation<br>Built by <a href="{AUTHOR_PORTFOLIO}" style="color:#c4b5fd;text-decoration:underline;">Arghyadip Pakhira</a></p>
<p style="margin:0;font-size:12px;"><a href="{safe_brand}" style="color:#c4b5fd;text-decoration:underline;">Open Variant</a></p>
</td></tr>
</table>
<!--[if mso]></td></tr></table><![endif]-->
</td></tr></table>
</body></html>"""
    text_parts = ["variant. | Experimentation Lab", heading, *paragraphs]
    if code is not None:
        text_parts.append("Invitation code:\n" + code)
    text_parts += [button + ":", url, note,
                   f"Variant · Open-source A/B experimentation\nBuilt by Arghyadip Pakhira ({AUTHOR_PORTFOLIO})"]
    return EmailContent(subject, "\n\n".join(text_parts) + "\n", html)


def account_link_email(origin: str, purpose: str, token: str) -> EmailContent:
    # Never put a recovery credential in a path/query or build a link from request headers.
    if purpose not in ("verify", "reset"):
        raise ValueError("Unknown account email purpose")
    link = origin + "/#" + urlencode({"account_action": purpose, "token": token})
    note = "If you did not request this, you can safely ignore this email. Do not share this link."
    if purpose == "verify":
        return render_email(
            origin, subject="Verify your email for Variant", eyebrow="ACCOUNT VERIFICATION",
            heading="Verify your email",
            paragraphs=("Welcome to Variant! Confirm this email address to enable secure account recovery.",
                        "Open the link while signed in to the same account. It expires in 24 hours and can only be used once."),
            button="Verify email", url=link, note=note, fallback=True,
        )
    return render_email(
        origin, subject="Reset your password for Variant", eyebrow="ACCOUNT SECURITY",
        heading="Reset your password",
        paragraphs=("We received a request to reset the password for your Variant account.",
                    "Use the secure link below to choose a new password. The link expires in 30 minutes and can only be used once."),
        button="Reset password", url=link, note=note, fallback=True,
    )


def password_changed_email(origin: str) -> EmailContent:
    return render_email(
        origin, subject="Your Variant password was changed", eyebrow="SECURITY NOTIFICATION",
        heading="Your password was changed",
        paragraphs=("The password for your Variant account has been successfully changed.",
                    "Other active sessions and outstanding password-reset links have been invalidated."),
        button="Open Variant", url=origin + "/",
        note="If you did not make this change, secure your account immediately or contact your Variant administrator.",
    )


def welcome_email(origin: str) -> EmailContent:
    return render_email(
        origin, subject="Welcome to Variant", eyebrow="WELCOME TO VARIANT",
        heading="Your experimentation workspace is ready.",
        paragraphs=("Welcome to Variant — an open-source A/B testing platform for developers and product teams.",
                    "Create your first experiment, plan a sample size, and explore your results from your private workspace."),
        button="Explore your workspace", url=origin + "/",
        note="This is an account notification, not a marketing subscription.",
    )


def invitation_email(origin: str, role: str, code: str) -> EmailContent:
    if role not in ("editor", "viewer"):
        raise ValueError("Invalid invitation role")
    return render_email(
        origin, subject="You have been invited to a Variant workspace", eyebrow="WORKSPACE INVITATION",
        heading="Collaborate on your next experiment.",
        paragraphs=(f"A workspace owner has invited you to join a Variant workspace as a {role}.",
                    "Sign in or create an account, then open Account & settings and paste this code into Invitation code under Workspaces, then select Join workspace. "
                    "The invitation is single-use and expires in 24 hours."),
        button="Open Variant", url=origin + "/", code=code,
        note="Keep this code private. If you were not expecting an invitation, you can ignore this email.",
    )
