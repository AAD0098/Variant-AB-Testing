"""Platform administrator endpoints."""

import os
from secrets import compare_digest

from fastapi import APIRouter, Depends, HTTPException

from api.dependencies.workspaces import get_store, user, rate, platform_admin
from api.schemas.accounts import Code
from api.services.errors import run

router = APIRouter()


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
