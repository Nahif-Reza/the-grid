from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.dependencies import DbSession, StudentNotBanned, StudentOnly
from app.schemas.ai import AIQuotaOut, AIRequestCreate, AIRequestOut
from app.schemas.common import Page, PageParams
from app.services import ai as ai_service

router = APIRouter(prefix="/me", tags=["ai"])


@router.post("/ai-requests", response_model=AIRequestOut, status_code=status.HTTP_201_CREATED)
def create_request(body: AIRequestCreate, student: StudentNotBanned, db: DbSession):
    """Takes several seconds: it waits for the AI's answer."""
    return ai_service.create_request(db, body.type, student)


@router.get("/ai-requests", response_model=Page[AIRequestOut])
def list_requests(params: Annotated[PageParams, Query()], student: StudentOnly, db: DbSession):
    return ai_service.list_requests(db, params, student)


@router.get("/ai-quota", response_model=AIQuotaOut)
def get_quota(student: StudentOnly, db: DbSession):
    return ai_service.get_quota(db, student)
