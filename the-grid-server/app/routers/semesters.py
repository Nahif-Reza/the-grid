from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.dependencies import CurrentUser, DbSession, ManagerOrAdvisor
from app.schemas.common import Page, PageParams
from app.schemas.semesters import SemesterCreate, SemesterOut, SemesterUpdate
from app.services import semesters as semesters_service

router = APIRouter(prefix="/semesters", tags=["semesters"])


@router.get("", response_model=Page[SemesterOut])
def list_semesters(params: Annotated[PageParams, Query()], _: CurrentUser, db: DbSession):
    return semesters_service.list_semesters(db, params)


@router.get("/current", response_model=SemesterOut)
def get_current_semester(db: DbSession):
    return semesters_service.get_current_semester(db)


@router.post("", response_model=SemesterOut, status_code=status.HTTP_201_CREATED)
def create_semester(body: SemesterCreate, by: ManagerOrAdvisor, db: DbSession):
    """Start a new semester. It becomes the current one, and the old one's sessions close."""
    return semesters_service.create_semester(db, body, by)


@router.post("/{semester_id}/set-current", response_model=SemesterOut)
def set_current_semester(semester_id: int, by: ManagerOrAdvisor, db: DbSession):
    """Go back to an existing semester. Its automatically closed sessions reopen."""
    return semesters_service.set_current_semester(db, semester_id, by)


@router.patch("/{semester_id}", response_model=SemesterOut)
def update_semester(semester_id: int, body: SemesterUpdate, _: ManagerOrAdvisor, db: DbSession):
    return semesters_service.update_semester(db, semester_id, body)
