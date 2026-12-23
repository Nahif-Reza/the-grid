from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.dependencies import DbSession, ManagerOrAdvisor
from app.schemas.common import Page
from app.schemas.roles import AnnouncementPermissionOut, ScopeCreate, ScopeFilter, ScopeOut, UserIdRequest
from app.services import scopes as scopes_service

router = APIRouter(tags=["scopes"])


@router.post("/scopes", response_model=ScopeOut, status_code=status.HTTP_201_CREATED)
def create_scope(body: ScopeCreate, by: ManagerOrAdvisor, db: DbSession):
    """Scope an Executive to an item, or assign a Trainer to a session."""
    return scopes_service.create_scope(db, body, by)


@router.get("/scopes", response_model=Page[ScopeOut])
def list_scopes(filters: Annotated[ScopeFilter, Query()], _: ManagerOrAdvisor, db: DbSession):
    return scopes_service.list_scopes(db, filters)


@router.post("/scopes/{scope_id}/remove", response_model=ScopeOut)
def remove_scope(scope_id: int, _: ManagerOrAdvisor, db: DbSession):
    return scopes_service.remove_scope(db, scope_id)


@router.post(
    "/announcement-permissions", response_model=AnnouncementPermissionOut, status_code=status.HTTP_201_CREATED,
)
def grant_announcement_permission(body: UserIdRequest, by: ManagerOrAdvisor, db: DbSession):
    return scopes_service.grant_announcement_permission(db, body.user_id, by)


@router.get("/announcement-permissions", response_model=list[AnnouncementPermissionOut])
def list_announcement_permissions(_: ManagerOrAdvisor, db: DbSession):
    return scopes_service.list_announcement_permissions(db)


@router.post("/announcement-permissions/{permission_id}/revoke", response_model=AnnouncementPermissionOut)
def revoke_announcement_permission(permission_id: int, _: ManagerOrAdvisor, db: DbSession):
    return scopes_service.revoke_announcement_permission(db, permission_id)
