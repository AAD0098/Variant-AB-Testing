"""Workspace membership, invitations, scoped ingestion keys and audit."""

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from api.dependencies.workspaces import get_store, user, owner, rate
from api.routes.auth import require_mailer
from api.schemas.accounts import Name, Code, Invite
from api.services.errors import run

router = APIRouter()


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
