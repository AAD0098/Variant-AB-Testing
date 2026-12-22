"""Consistent error handling for storage operations."""

import logging
from fastapi import HTTPException

logger = logging.getLogger(__name__)


def run(operation, *args, **kwargs):
    try:
        return operation(*args, **kwargs)
    except HTTPException:
        raise
    except KeyError as exc:
        raise HTTPException(status_code=404,detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400,detail=str(exc)) from exc
    except Exception as exc:
        # Never expose database connection strings or driver diagnostics to clients.
        logger.error("Storage operation failed: %s", type(exc).__name__)
        raise HTTPException(status_code=503,detail="Database operation failed") from exc
