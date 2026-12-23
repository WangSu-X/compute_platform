from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_session
from app.services.cluster_service import get_nodes

router = APIRouter(prefix="/nodes", tags=["nodes"])


@router.get("")
def list_nodes(session: Session = Depends(get_session)) -> list[dict]:
    return get_nodes(session)
