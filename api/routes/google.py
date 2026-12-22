"""Browser-bound Google OAuth start, linking and callback."""

import logging
import re
from secrets import compare_digest, token_urlsafe

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse

from api.dependencies.workspaces import get_store, csrf, rate, ip, cookie_name, user, set_session
from api.schemas.accounts import EmailAddress, GoogleLink
from api.services.account_email import get_mailer
from api.services.errors import run
from api.services.google_signin import CALLBACK_PATH, google_settings
from database.workspaces import GoogleAccountConflict, GOOGLE_FLOW_TTL, digest

router = APIRouter()
GOOGLE_FLOW_TOKEN=re.compile(r"^[A-Za-z0-9_-]{43}$")
logger = logging.getLogger(__name__)


@router.get("/auth/options")
def auth_options():
    return {"google_enabled": google_settings() is not None}


def google_cookie(settings):
    return "__Host-variant_google_flow" if settings.secure_cookie else "variant_google_flow"


def start_google(request, response, db, account_id=None):
    settings = google_settings()
    if not settings:
        raise HTTPException(503, "Google sign-in is unavailable on this installation")
    if request.headers.get("origin") != settings.origin:
        raise HTTPException(403, "Start Google sign-in from the configured dashboard URL")
    rate(db, "google-start-ip:" + ip(request), 20, GOOGLE_FLOW_TTL)
    session_token = request.cookies.get(cookie_name(request))
    if account_id is None and run(db.session, session_token):
        raise HTTPException(409, "Sign out before starting a new sign-in")
    state, nonce, verifier = (token_urlsafe(32) for _ in range(3))
    run(db.start_google_flow, state, verifier, nonce, account_id, session_token if account_id else None)
    response.headers["Cache-Control"] = "no-store"
    response.set_cookie(google_cookie(settings), verifier, max_age=GOOGLE_FLOW_TTL, httponly=True,
                        secure=settings.secure_cookie, samesite="lax", path="/")
    return {"authorization_url": settings.authorization_url(state, nonce, verifier)}


@router.post("/auth/google/start", dependencies=[Depends(csrf)])
def google_start(request: Request, response: Response, db=Depends(get_store)):
    return start_google(request, response, db)


@router.post("/auth/google/link")
def google_link(payload: GoogleLink, request: Request, response: Response, account=Depends(user), db=Depends(get_store)):
    if not account["password_enabled"] or account["google_linked"]:
        raise HTTPException(409, "A Google account is already linked or cannot be added")
    rate(db, "google-link-password:" + account["id"], 5, GOOGLE_FLOW_TTL)
    run(db.confirm_password, account["id"], payload.password)
    return start_google(request, response, db, account["id"])


def google_result(result, settings=None):
    response = RedirectResponse("/#google=" + result, status_code=303,
                                headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})
    if settings:
        response.delete_cookie(google_cookie(settings), path="/", secure=settings.secure_cookie,
                               httponly=True, samesite="lax")
    return response


@router.get(CALLBACK_PATH.removeprefix("/api/v2"), include_in_schema=False)
def google_callback(request: Request, background: BackgroundTasks, db=Depends(get_store)):
    settings = google_settings()
    if not settings:
        return google_result("unavailable")
    rate(db, "google-callback-ip:" + ip(request), 30, GOOGLE_FLOW_TTL)
    states = request.query_params.getlist("state")
    verifier = request.cookies.get(google_cookie(settings), "")
    if len(states) != 1 or not GOOGLE_FLOW_TOKEN.fullmatch(states[0]) or not GOOGLE_FLOW_TOKEN.fullmatch(verifier):
        return google_result("invalid")
    flow = run(db.consume_google_flow, states[0], verifier)
    if not flow:
        return google_result("invalid")
    if request.query_params.get("error"):
        return google_result("cancelled", settings)
    session_token = request.cookies.get(cookie_name(request))
    account = run(db.session, session_token)
    linking = flow["user_id"] is not None
    if linking:
        if (not account or account["id"] != flow["user_id"]
                or not compare_digest(digest(session_token), flow["session_digest"])):
            return google_result("invalid", settings)
    elif account:
        return google_result("invalid", settings)
    codes = request.query_params.getlist("code")
    if len(codes) != 1 or not 1 <= len(codes[0]) <= 4096:
        return google_result("invalid", settings)
    try:
        identity = settings.exchange(codes[0], verifier, flow["nonce"])
        email = EmailAddress(email=identity.email).email
    except ValueError:
        return google_result("invalid", settings)
    try:
        if linking:
            db.link_google_account(flow["user_id"], session_token, identity.subject)
            return google_result("linked", settings)
        token, created = db.google_session(identity.subject, email, identity.name)
    except GoogleAccountConflict:
        return google_result("link-conflict" if linking else "existing", settings)
    except Exception as exc:
        # Do not expose provider identity data or database diagnostics.
        logger.error("Google sign-in storage operation failed: %s", type(exc).__name__)
        return google_result("unavailable", settings)
    response = google_result("signed-in", settings)
    set_session(request, response, token)
    if created and (mailer := get_mailer()):
        background.add_task(mailer.send_welcome, email)
    return response
