from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_session
from app.services.cluster_service import get_summary

router = APIRouter(prefix="/cluster", tags=["cluster"])


@router.get("/summary")
def cluster_summary(session: Session = Depends(get_session)) -> dict:
    return get_summary(session)
