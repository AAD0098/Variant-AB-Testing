"""Password sessions, account email verification and recovery."""

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response

from api.dependencies.workspaces import (get_store, cookie_name, set_session, clear_session, csrf, rate, ip, user)
from api.schemas.accounts import EmailAddress, Login, Signup, PasswordChange, AccountToken, PasswordReset
from api.services.account_email import deliver_account_link, get_mailer
from api.services.errors import run

router = APIRouter()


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
