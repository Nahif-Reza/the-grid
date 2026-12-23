from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.dependencies import AdvisorOnly, DbSession, ManagerOrAdvisor
from app.schemas.common import MessageOut, Page
from app.schemas.roles import AdvisorCreate, UserIdRequest, UserRoleFilter, UserRoleOut
from app.services import roles as roles_service

router = APIRouter(tags=["roles"])


@router.get("/user-roles", response_model=Page[UserRoleOut])
def list_user_roles(filters: Annotated[UserRoleFilter, Query()], _: ManagerOrAdvisor, db: DbSession):
    return roles_service.list_user_roles(db, filters)


@router.post("/managers", response_model=UserRoleOut, status_code=status.HTTP_201_CREATED)
def appoint_manager(body: UserIdRequest, by: AdvisorOnly, db: DbSession):
    return roles_service.appoint_manager(db, body.user_id, by)


@router.post("/executives", response_model=UserRoleOut, status_code=status.HTTP_201_CREATED)
def add_executive(body: UserIdRequest, by: AdvisorOnly, db: DbSession):
    return roles_service.add_executive(db, body.user_id, by)


@router.post("/advisors", response_model=UserRoleOut, status_code=status.HTTP_201_CREATED)
def add_advisor(body: UserIdRequest, by: AdvisorOnly, db: DbSession):
    """Make an existing user an Advisor."""
    return roles_service.add_advisor(db, body.user_id, by)


@router.post("/advisors/new", response_model=UserRoleOut, status_code=status.HTTP_201_CREATED)
def create_advisor(body: AdvisorCreate, by: AdvisorOnly, db: DbSession):
    """Create an account for a new Advisor. They sign in with Google later, matched by email."""
    return roles_service.create_advisor(db, body, by)


@router.post("/advisors/leave", response_model=MessageOut)
def leave_advisor(user: AdvisorOnly, db: DbSession):
    roles_service.leave_advisor(db, user)
    return MessageOut(detail="You are no longer an Advisor")


@router.post("/user-roles/{role_id}/remove", response_model=UserRoleOut)
def remove_role(role_id: int, by: ManagerOrAdvisor, db: DbSession):
    return roles_service.remove_role(db, role_id, by)
