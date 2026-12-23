from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.dependencies import CurrentUser, DbSession, ManagerOrAdvisor, OptionalUser
from app.schemas.common import Page
from app.schemas.seminars import SeminarCreate, SeminarFilter, SeminarListItemOut, SeminarOut, SeminarUpdate
from app.services import seminars as seminars_service

router = APIRouter(prefix="/seminars", tags=["seminars"])


# Where a route takes CurrentUser, the service checks the scope on that seminar.

@router.get("", response_model=Page[SeminarListItemOut])
def list_seminars(filters: Annotated[SeminarFilter, Query()], db: DbSession):
    return seminars_service.list_seminars(db, filters)


@router.get("/{seminar_id}", response_model=SeminarOut)
def get_seminar(seminar_id: int, user: OptionalUser, db: DbSession):
    return seminars_service.get_seminar(db, seminar_id, user)


@router.post("", response_model=SeminarOut, status_code=status.HTTP_201_CREATED)
def create_seminar(body: SeminarCreate, by: ManagerOrAdvisor, db: DbSession):
    return seminars_service.create_seminar(db, body, by)


@router.patch("/{seminar_id}", response_model=SeminarOut)
def update_seminar(seminar_id: int, body: SeminarUpdate, user: CurrentUser, db: DbSession):
    return seminars_service.update_seminar(db, seminar_id, body, user)


@router.post("/{seminar_id}/publish", response_model=SeminarOut)
def publish_seminar(seminar_id: int, user: CurrentUser, db: DbSession):
    """Lock the registration form."""
    return seminars_service.publish_seminar(db, seminar_id, user)
