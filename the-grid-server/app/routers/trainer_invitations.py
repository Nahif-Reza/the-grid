from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.dependencies import CurrentUser, DbSession, ManagerOrAdvisor
from app.schemas.common import Page
from app.schemas.roles import (
    TrainerInvitationCreate, TrainerInvitationFilter, TrainerInvitationOut, TrainerInvitationRespond,
)
from app.services import trainer_invitations as trainer_invitations_service

router = APIRouter(tags=["trainer invitations"])


@router.post("/trainer-invitations", response_model=TrainerInvitationOut, status_code=status.HTTP_201_CREATED)
def create_invitation(body: TrainerInvitationCreate, by: ManagerOrAdvisor, db: DbSession):
    return trainer_invitations_service.create_invitation(db, body, by)


@router.get("/trainer-invitations", response_model=Page[TrainerInvitationOut])
def list_invitations(filters: Annotated[TrainerInvitationFilter, Query()], _: ManagerOrAdvisor, db: DbSession):
    return trainer_invitations_service.list_invitations(db, filters)


@router.get("/me/trainer-invitations", response_model=list[TrainerInvitationOut])
def list_my_invitations(user: CurrentUser, db: DbSession):
    return trainer_invitations_service.list_my_invitations(db, user)


@router.post("/trainer-invitations/{invitation_id}/respond", response_model=TrainerInvitationOut)
def respond(invitation_id: int, body: TrainerInvitationRespond, user: CurrentUser, db: DbSession):
    return trainer_invitations_service.respond(db, invitation_id, body.accept, user)
