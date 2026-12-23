from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.dependencies import CurrentUser, DbSession, OptionalUser
from app.schemas.common import Page
from app.schemas.contests import (
    ContestAdminOut, ContestCreate, ContestFilter, ContestListItemOut, ContestOut, ContestStandingOut,
    ExternalContestUpdate, InternalContestUpdate, PaymentDeadlineExtend,
)
from app.services import contests as contests_service

router = APIRouter(prefix="/contests", tags=["contests"])


# Where a route takes CurrentUser, the service checks the role and the scope on that contest.

@router.get("", response_model=Page[ContestListItemOut])
def list_contests(filters: Annotated[ContestFilter, Query()], user: OptionalUser, db: DbSession):
    """`upcoming=true` also includes running contests; `upcoming=false` gives the finished ones."""
    return contests_service.list_contests(db, filters, user)


@router.get("/{contest_id}", response_model=ContestAdminOut | ContestOut)
def get_contest(contest_id: int, user: OptionalUser, db: DbSession):
    """The contest's staff also get the password."""
    return contests_service.get_contest(db, contest_id, user)


@router.post("", response_model=ContestAdminOut, status_code=status.HTTP_201_CREATED)
def create_contest(body: ContestCreate, by: CurrentUser, db: DbSession):
    return contests_service.create_contest(db, body, by)


@router.patch("/{contest_id}", response_model=ContestAdminOut)
def update_contest(
    contest_id: int, body: InternalContestUpdate | ExternalContestUpdate, user: CurrentUser, db: DbSession,
):
    return contests_service.update_contest(db, contest_id, body, user)


@router.post("/{contest_id}/publish", response_model=ContestAdminOut)
def publish_contest(contest_id: int, user: CurrentUser, db: DbSession):
    return contests_service.publish_contest(db, contest_id, user)


@router.post("/{contest_id}/payment-deadline", response_model=ContestAdminOut)
def extend_payment_deadline(contest_id: int, body: PaymentDeadlineExtend, user: CurrentUser, db: DbSession):
    return contests_service.extend_payment_deadline(db, contest_id, body.payment_deadline, user)


@router.get("/{contest_id}/standings", response_model=list[ContestStandingOut])
def list_standings(contest_id: int, user: OptionalUser, db: DbSession):
    return contests_service.list_standings(db, contest_id, user)
