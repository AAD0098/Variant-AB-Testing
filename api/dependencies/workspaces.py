"""Workspace storage, session cookies, CSRF, authorization and rate limits."""

from functools import lru_cache
import os
import re

from fastapi import Depends, HTTPException, Request

from api.services.errors import run
from database.workspaces import WorkspaceStore, SESSION_TTL

WS_ID=re.compile(r"^[a-f0-9]{32}$")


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
