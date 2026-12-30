from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.config import settings
from app.core.dependencies import active_roles
from app.models import ExternalTrainerProfile, TrainerInvitation, User, UserRole
from app.models.enums import Role, TrainerInvitationStatus, TrainerType
from app.schemas.common import Page
from app.schemas.roles import (
    ExternalTrainerInvite, InternalTrainerInvite, TrainerInvitationCreate, TrainerInvitationFilter, TrainerInvitationOut,
)
from app.services.users import get_user


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, detail)


def _internal_invitee(db: Session, body: InternalTrainerInvite) -> User:
    user = get_user(db, body.user_id)
    if Role.STUDENT not in active_roles(user):
        raise _conflict("Only a Student can be an internal trainer")
    return user 


def _external_invitee(db: Session, body: ExternalTrainerInvite) -> User:
    email = body.email.lower()
    user = db.scalar(select(User).where(func.lower(User.email) == email))
    if user:
        # An earlier invitation may have expired or been declined. Reuse that account.
        if user.external_trainer_profile is None:
            raise _conflict("This email belongs to an account that isn't an external Trainer")
        return user

    user = User(
        email=email,
        name=body.name,
        gender=body.gender,
        profile_picture=settings.default_profile_picture,
        external_trainer_profile=ExternalTrainerProfile(
            organization=body.organization,
            university_name=body.university_name,
            codeforces_profile=body.codeforces_profile,
        ),
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError: 
        db.rollback()
        raise _conflict("An account with this email was just created. Try again.")
    return user


def create_invitation(db: Session, body: TrainerInvitationCreate, by: User) -> TrainerInvitation:
    if isinstance(body, InternalTrainerInvite):
        user = _internal_invitee(db, body)
    else:
        user = _external_invitee(db, body)

    db.refresh(user, with_for_update=True)

    if Role.TRAINER in active_roles(user):
        raise _conflict(f"{user.name} is already a Trainer")
    if db.scalar(select(TrainerInvitation.id).where(
        TrainerInvitation.invitee_user_id == user.id,
        TrainerInvitation.status == TrainerInvitationStatus.PENDING,
        TrainerInvitation.expires_at > datetime.now(timezone.utc),
    )):
        raise _conflict(f"{user.name} already has a pending invitation")

    invitation = TrainerInvitation(
        invitee_user_id=user.id,
        invited_by=by.id,
        status=TrainerInvitationStatus.PENDING,
    )
    db.add(invitation)
    db.commit()
    db.refresh(invitation)
    return invitation


def list_invitations(db: Session, filters: TrainerInvitationFilter) -> Page[TrainerInvitationOut]:
    stmt = select(TrainerInvitation)
    if filters.status:
        stmt = stmt.where(TrainerInvitation.status == filters.status)

    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.options(selectinload(TrainerInvitation.invitee_user), selectinload(TrainerInvitation.invited_by_user))
        .order_by(TrainerInvitation.invited_at.desc(), TrainerInvitation.id.desc())
        .offset(filters.offset)
        .limit(filters.size)
    ).all()
    return Page[TrainerInvitationOut](items=rows, total=total, page=filters.page, size=filters.size)


def list_my_invitations(db: Session, user: User) -> list[TrainerInvitation]:
    return db.scalars(
        select(TrainerInvitation)
        .where(TrainerInvitation.invitee_user_id == user.id)
        .options(selectinload(TrainerInvitation.invited_by_user))
        .order_by(TrainerInvitation.invited_at.desc(), TrainerInvitation.id.desc())
    ).all()


def expire_invitations(db: Session) -> None:
    """Job."""
    db.execute(
        update(TrainerInvitation)
        .where(
            TrainerInvitation.status == TrainerInvitationStatus.PENDING,
            TrainerInvitation.expires_at <= datetime.now(timezone.utc),
        )
        .values(status=TrainerInvitationStatus.EXPIRED)
    )
    db.commit()


def respond(db: Session, invitation_id: int, accept: bool, user: User) -> TrainerInvitation:
    # Lock the invitation, so accepting and declining at once can't both succeed.
    invitation = db.get(TrainerInvitation, invitation_id, with_for_update=True)
    if invitation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Invitation not found")
    if invitation.invitee_user_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This invitation was sent to someone else")
    now = datetime.now(timezone.utc)
    # Check the date too: the job that sets EXPIRED runs only once a day.
    if invitation.status == TrainerInvitationStatus.EXPIRED or (
        invitation.status == TrainerInvitationStatus.PENDING and invitation.expires_at <= now
    ):
        raise _conflict("This invitation has expired")
    if invitation.status != TrainerInvitationStatus.PENDING:
        raise _conflict("You already responded to this invitation")

    invitation.status = TrainerInvitationStatus.ACCEPTED if accept else TrainerInvitationStatus.DECLINED
    invitation.responded_at = now
    if accept:
        db.add(UserRole(
            user_id=user.id,
            role=Role.TRAINER,
            trainer_type=TrainerType.EXTERNAL if user.external_trainer_profile else TrainerType.INTERNAL,
            assigned_by=invitation.invited_by,
        ))
    try:
        db.commit()
    except IntegrityError:  # the one-active-role-per-user index
        db.rollback()
        raise _conflict("You are already a Trainer")
    db.refresh(invitation)
    return invitation
