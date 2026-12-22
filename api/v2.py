"""Compose the Variant V2 API routers."""

from fastapi import APIRouter, Depends

from api.dependencies.workspaces import get_store, _store
from api.routes import auth, google, workspaces, admin, experiments, sdk

router=APIRouter(prefix="/api/v2",tags=["Variant 2.1"])


@router.get("/health")
def health(db=Depends(get_store)):
    return {"status":"ok","version":"2.1","storage":db.kind,"schema_ready":True}

for group in (auth, google, workspaces, admin, experiments, sdk):
    router.include_router(group.router)
