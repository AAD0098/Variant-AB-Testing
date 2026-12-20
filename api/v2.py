"""Variant 2.0 session-authenticated workspace and ingestion API."""
import logging
from email.errors import HeaderParseError
from email.headerregistry import Address
import os
import re
from functools import lru_cache
from math import isfinite
from secrets import compare_digest, token_urlsafe
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field, field_validator

from api.account_email import deliver_account_link, get_mailer
from api.google_signin import CALLBACK_PATH, google_settings
from api.main import ExperimentIn, EventIn, CSVIn, run
from api.import_csv import parse_csv
from database.workspaces import GoogleAccountConflict, WorkspaceStore, GOOGLE_FLOW_TTL, SESSION_TTL, digest

router=APIRouter(prefix="/api/v2",tags=["Variant 2.0"])
WS_ID=re.compile(r"^[a-f0-9]{32}$")
GOOGLE_FLOW_TOKEN=re.compile(r"^[A-Za-z0-9_-]{43}$")
logger = logging.getLogger(__name__)

@lru_cache(maxsize=4)
def _store(url,path):
    return WorkspaceStore(database_url=url,sqlite_path=path)

def get_store():
    url=os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL")
    path=os.getenv("AB_TEST_SQLITE_PATH")
    if not url and (os.getenv("VERCEL") or os.getenv("AB_REQUIRE_POSTGRES")=="1"):
        raise HTTPException(503,"PostgreSQL is not configured")
    if not url and not path:
        # Explicit persistence, even in local development.
        path="./variant-local.sqlite3"
    db=_store(url,None if url else path)
    run(db.initialize)
    return db

def secure(request):
    return bool(os.getenv("VERCEL")) or request.url.scheme=="https"

def cookie_name(request):
    return "__Host-variant_session" if secure(request) else "variant_session"

def set_session(request,response,token):
    response.set_cookie(cookie_name(request),token,max_age=SESSION_TTL,httponly=True,
                        secure=secure(request),samesite="lax",path="/")

def clear_session(request,response):
    response.delete_cookie(cookie_name(request),path="/",secure=secure(request),httponly=True,samesite="lax")

def csrf(request:Request):
    # A hostile webpage cannot set this custom header without a successful CORS
    # preflight. We do not permit cross-origin session requests.
    if request.headers.get("x-variant-request")!="1" or request.headers.get("sec-fetch-site")=="cross-site":
        raise HTTPException(403,"Same-origin request required")

def rate(db,key,max_hits,seconds):
    if not run(db.limit,key,max_hits,seconds):
        raise HTTPException(429,"Rate limit exceeded. Please try later.",headers={"Retry-After":str(seconds)})

def ip(request):
    # Vercel overwrites x-vercel-forwarded-for. Do not trust client-supplied XFF
    # in local/non-Vercel execution. No raw addresses are persisted.
    if os.getenv("VERCEL"):
        return (request.headers.get("x-vercel-forwarded-for") or "unknown").split(",")[0].strip()
    return request.client.host if request.client else "unknown"

def user(request:Request,db=Depends(get_store)):
    token=request.cookies.get(cookie_name(request))
    row=run(db.session,token)
    if not row:
        raise HTTPException(401,"Sign in to continue")
    if request.method not in ("GET","HEAD","OPTIONS"):
        csrf(request)
        rate(db,"user:"+row["id"],120,60)
    return row

def context(request:Request,account=Depends(user),db=Depends(get_store)):
    wid=request.headers.get("x-workspace-id","")
    if not WS_ID.fullmatch(wid):
        raise HTTPException(400,"Select a workspace")
    role=run(db.membership,account["id"],wid)
    if not role:
        raise HTTPException(404,"Workspace not found")
    return {"wid":wid,"uid":account["id"],"role":role}

def editor(ctx=Depends(context)):
    if ctx["role"] not in ("owner","editor"):
        raise HTTPException(403,"Editor access required")
    return ctx

def owner(ctx=Depends(context)):
    if ctx["role"]!="owner":
        raise HTTPException(403,"Workspace owner access required")
    return ctx

def platform_admin(account=Depends(user)):
    if not account["platform_admin"]:
        raise HTTPException(403,"Platform administrator access required")
    return account

def sdk_context(request:Request,db=Depends(get_store)):
    auth=request.headers.get("authorization","")
    if not auth.startswith("Bearer "):
        raise HTTPException(401,"SDK bearer key required")
    key=run(db.key_workspace,auth[7:])
    if not key:
        raise HTTPException(401,"Invalid or revoked SDK key")
    rate(db,"sdk:"+key["id"],120,60)
    return key["workspace_id"]

class EmailAddress(BaseModel):
    email: str=Field(min_length=3,max_length=254)

    @field_validator("email")
    @classmethod
    def normalize(cls,value):
        email=value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email):
            raise ValueError("Enter a valid email address")
        return email

class Login(EmailAddress):
    password: str=Field(min_length=1,max_length=256)

class Signup(Login):
    name: str=Field(min_length=1,max_length=80)
    password: str=Field(min_length=12,max_length=256)
    @field_validator("name")
    @classmethod
    def name_clean(cls,value):
        value=value.strip()
        if not value:
            raise ValueError("Name is required")
        return value

class Name(BaseModel):
    name: str=Field(min_length=1,max_length=80)
    @field_validator("name")
    @classmethod
    def clean(cls,value):
        if not value.strip():
            raise ValueError("Name is required")
        return value.strip()

class PasswordChange(BaseModel):
    current: str=Field(min_length=1,max_length=256)
    new: str=Field(min_length=12,max_length=256)

class AccountToken(BaseModel):
    token: str = Field(min_length=43, max_length=43, pattern=r"^[A-Za-z0-9_-]+$")

class PasswordReset(AccountToken):
    password: str = Field(min_length=12, max_length=256)

class GoogleLink(BaseModel):
    password: str = Field(min_length=1, max_length=256)

class Invite(BaseModel):
    role: Literal["editor","viewer"]="editor"
    email: str | None = Field(default=None, min_length=3, max_length=254)

    @field_validator("email")
    @classmethod
    def normalize_recipient(cls, value):
        if value is None:
            return None
        email = EmailAddress(email=value).email
        try:
            address = Address(addr_spec=email)
            if not address.username or not address.domain:
                raise ValueError("Invalid recipient")
        except (HeaderParseError, ValueError):
            raise ValueError("Enter one valid email address") from None
        return email

class Code(BaseModel):
    code: str=Field(min_length=16,max_length=150)

class Assignment(BaseModel):
    experiment_id: str=Field(min_length=1,max_length=96)
    user_id: str=Field(min_length=1,max_length=200)

@router.get("/health")
def health(db=Depends(get_store)):
    return {"status":"ok","version":"2.0","storage":db.kind,"schema_ready":True}

@router.post("/auth/signup",status_code=201,dependencies=[Depends(csrf)])
def signup(payload:Signup,request:Request,response:Response,background:BackgroundTasks,db=Depends(get_store)):
    rate(db,"signup-ip:"+ip(request),10,3600)
    uid=run(db.register,payload.email,payload.name,payload.password)
    set_session(request,response,run(db.new_session,uid))
    if mailer := get_mailer():
        background.add_task(deliver_account_link, db, mailer, payload.email, "verify")
    return {"ok":True}

@router.post("/auth/login",dependencies=[Depends(csrf)])
def login(payload:Login,request:Request,response:Response,db=Depends(get_store)):
    rate(db,"login-ip:"+ip(request),40,600)
    rate(db,"login-email:"+payload.email,8,600)
    token=run(db.login_session,payload.email,payload.password)
    if not token:
        raise HTTPException(401,"Incorrect email or password")
    old=request.cookies.get(cookie_name(request))
    if old:
        run(db.logout,old)
    set_session(request,response,token)
    return {"ok":True}

@router.post("/auth/logout",dependencies=[Depends(csrf)])
def logout(request:Request,response:Response,db=Depends(get_store)):
    run(db.logout,request.cookies.get(cookie_name(request)))
    clear_session(request,response)
    return {"ok":True}

@router.post("/auth/password")
def change_password(payload:PasswordChange,request:Request,response:Response,background:BackgroundTasks,account=Depends(user),db=Depends(get_store)):
    rate(db,"password:"+account["id"],5,600)
    token=run(db.change_password,account["id"],payload.current,payload.new)
    set_session(request,response,token)
    if account["email_verified"] and (mailer := get_mailer()):
        background.add_task(mailer.send_password_changed, account["email"])
    return {"ok":True}

def require_mailer():
    mailer = get_mailer()
    if mailer is None:
        raise HTTPException(503, "Account email is unavailable on this installation")
    return mailer


@router.post("/auth/email/resend", status_code=202)
def resend_verification(background: BackgroundTasks, account=Depends(user), db=Depends(get_store)):
    mailer = require_mailer()
    rate(db, "email-verification:" + account["id"], 5, 3600)
    background.add_task(deliver_account_link, db, mailer, account["email"], "verify")
    return {"ok": True}


@router.post("/auth/email/verify")
def verify_email(payload: AccountToken, background: BackgroundTasks, account=Depends(user), db=Depends(get_store)):
    rate(db, "email-verify:" + account["id"], 15, 600)
    run(db.verify_email, account["id"], payload.token)
    # Verification consumes every verification token, so welcome is queued once.
    if mailer := get_mailer():
        background.add_task(mailer.send_welcome, account["email"])
    return {"ok": True}


@router.post("/auth/forgot-password", status_code=202, dependencies=[Depends(csrf)])
def forgot_password(payload: EmailAddress, request: Request, background: BackgroundTasks, db=Depends(get_store)):
    mailer = require_mailer()
    rate(db, "password-reset-request-ip:" + ip(request), 20, 3600)
    # Hide both account lookup and mail delivery behind the same accepted response.
    if run(db.limit, "password-reset-request-email:" + payload.email, 5, 3600):
        background.add_task(deliver_account_link, db, mailer, payload.email, "reset")
    return {"ok": True}


@router.post("/auth/reset-password", dependencies=[Depends(csrf)])
def reset_password(payload: PasswordReset, request: Request, background: BackgroundTasks, db=Depends(get_store)):
    rate(db, "password-reset-attempt:" + ip(request), 15, 600)
    email = run(db.reset_password, payload.token, payload.password)
    if mailer := get_mailer():
        background.add_task(mailer.send_password_changed, email)
    return {"ok": True}


@router.get("/me")
def me(account=Depends(user),db=Depends(get_store)):
    return {"user":account,"workspaces":run(db.workspaces,account["id"]), "account_email_enabled": get_mailer() is not None}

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

@router.post("/workspaces",status_code=201)
def create_workspace(payload:Name,account=Depends(user),db=Depends(get_store)):
    return run(db.create_workspace,account["id"],payload.name)

@router.post("/workspaces/join")
def join(payload:Code,account=Depends(user),db=Depends(get_store)):
    rate(db,"invite-accept:"+account["id"],20,600)
    return run(db.accept,account["id"],payload.code)

@router.get("/members")
def members(ctx=Depends(owner),db=Depends(get_store)):
    return run(db.members,ctx["wid"])

@router.post("/invites",status_code=201)
def invite(payload:Invite,background:BackgroundTasks,ctx=Depends(owner),account=Depends(user),db=Depends(get_store)):
    # Manual bearer-code invitations still work without mail. A verified owner
    # must explicitly supply a recipient to request outbound delivery.
    if payload.email:
        if not account["email_verified"]:
            raise HTTPException(403, "Verify your email before sending invitations")
        mailer = require_mailer()
        rate(db, "invitation-email-owner:" + account["id"], 5, 3600)
        rate(db, "invitation-email-recipient:" + payload.email, 3, 3600)
    result = run(db.invite,ctx["wid"],ctx["uid"],payload.role)
    if payload.email:
        background.add_task(mailer.send_invitation, payload.email, result["role"], result["code"])
    return result

@router.delete("/members/{uid}")
def remove(uid:str,ctx=Depends(owner),db=Depends(get_store)):
    run(db.remove_member,ctx["wid"],ctx["uid"],uid)
    return {"ok":True}

@router.get("/keys")
def keys(ctx=Depends(owner),db=Depends(get_store)):
    return run(db.keys,ctx["wid"])

@router.post("/keys",status_code=201)
def create_key(payload:Name,ctx=Depends(owner),db=Depends(get_store)):
    return run(db.new_key,ctx["wid"],ctx["uid"],payload.name)

@router.delete("/keys/{kid}")
def revoke_key(kid:str,ctx=Depends(owner),db=Depends(get_store)):
    run(db.revoke_key,ctx["wid"],ctx["uid"],kid)
    return {"ok":True}

@router.get("/audit")
def audit(ctx=Depends(owner),db=Depends(get_store)):
    return run(db.audit_list,ctx["wid"])

@router.post("/admin/claim")
def claim(payload:Code,account=Depends(user),db=Depends(get_store)):
    rate(db,"admin-claim:"+account["id"],5,3600)
    expected=os.getenv("VARIANT_ADMIN_SETUP_TOKEN","")
    if len(expected)<32 or not compare_digest(payload.code.encode(),expected.encode()):
        raise HTTPException(403,"Platform administrator setup is unavailable or code is invalid")
    run(db.claim_admin,account["id"])
    return {"ok":True}

@router.get("/admin/summary")
def admin(account=Depends(platform_admin),db=Depends(get_store)):
    return run(db.admin_summary)

@router.get("/experiments")
def list_experiments(ctx=Depends(context),db=Depends(get_store)):
    return run(db.experiment_list,ctx["wid"])

@router.post("/experiments",status_code=201)
def create_experiment(payload:ExperimentIn,ctx=Depends(editor),db=Depends(get_store)):
    return run(db.experiment_create,ctx["wid"],ctx["uid"],payload.model_dump())

@router.post("/experiments/{eid}/status/{status}")
def transition(eid:str,status:str,ctx=Depends(editor),db=Depends(get_store)):
    return run(db.experiment_transition,ctx["wid"],ctx["uid"],eid,status)

@router.get("/experiments/{eid}/report")
def report(eid:str,alpha:float=.05,ctx=Depends(context),db=Depends(get_store)):
    if not isfinite(alpha) or not 0<alpha<1:
        raise HTTPException(400,"alpha must be between 0 and 1")
    return run(db.experiment_report,ctx["wid"],eid,alpha)

@router.post("/experiments/{eid}/assign/{participant}")
def assign(eid:str,participant:str,ctx=Depends(editor),db=Depends(get_store)):
    return run(db.experiment_assign,ctx["wid"],eid,participant)

@router.post("/events",status_code=201)
def event(payload:EventIn,ctx=Depends(editor),db=Depends(get_store)):
    return run(db.experiment_event,ctx["wid"],payload.model_dump())

@router.post("/experiments/{eid}/import")
def import_csv(eid:str,payload:CSVIn,ctx=Depends(editor),db=Depends(get_store)):
    return run(db.experiment_import,ctx["wid"],ctx["uid"],eid,run(parse_csv,payload.csv))

@router.post("/sdk/assign")
def sdk_assign(payload:Assignment,wid=Depends(sdk_context),db=Depends(get_store)):
    return run(db.experiment_assign,wid,payload.experiment_id,payload.user_id)

@router.post("/sdk/track",status_code=201)
def sdk_track(payload:EventIn,wid=Depends(sdk_context),db=Depends(get_store)):
    return run(db.experiment_event,wid,payload.model_dump())
