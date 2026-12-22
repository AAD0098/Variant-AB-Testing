"""Workspace bearer-key ingestion endpoints for the server-side SDK."""

from fastapi import APIRouter, Depends

from api.dependencies.workspaces import get_store, sdk_context
from api.schemas.experiments import Assignment, EventIn
from api.services.errors import run

router = APIRouter()


@router.post("/sdk/assign")
def sdk_assign(payload:Assignment,wid=Depends(sdk_context),db=Depends(get_store)):
    return run(db.experiment_assign,wid,payload.experiment_id,payload.user_id)


@router.post("/sdk/track",status_code=201)
def sdk_track(payload:EventIn,wid=Depends(sdk_context),db=Depends(get_store)):
    return run(db.experiment_event,wid,payload.model_dump())
