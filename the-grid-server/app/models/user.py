from datetime import datetime, timezone

from sqlalchemy import String, DateTime
from sqlalchemy import Enum as SQAlchemyEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.models.enums import Gender

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.student_profile import StudentProfile
    from app.models.external_trainer_profile import ExternalTrainerProfile
    from app.models.advisor_profile import AdvisorProfile
    from app.models.user_role import UserRole
    from app.models.trainer_invitation import TrainerInvitation
    from app.models.scope import Scope 
    from app.models.announcement_permission import AnnouncementPermission
    from app.models.semester import Semester
    from app.models.session import Session
    from app.models.session_enrollment import SessionEnrollment
    from app.models.session_material import SessionMaterial
    from app.models.contest import Contest
    from app.models.contest_standing import ContestStanding
    from app.models.registration import Registration
    from app.models.payment import Payment
    from app.models.seminar import Seminar
    from app.models.ranking_entry import RankingEntry
    from app.models.hall_of_fame_entry import HallOfFameEntry
    from app.models.ban import Ban
    from app.models.ai_request import AIRequest
    from app.models.notification import Notification
    from app.models.announcement import Announcement
    from app.models.sent_email import SentEmail
    from app.models.mention import Mention
    from app.models.history_entry import HistoryEntry
    from app.models.club_info import ClubInfo
    from app.models.audit_log import AuditLog

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)

    email: Mapped[str] = mapped_column(String, unique=True, 
                                       nullable=False)

    name: Mapped[str] = mapped_column(String, 
                                      nullable=False)

    gender: Mapped[Gender] = mapped_column(SQAlchemyEnum(Gender), 
                                           nullable=False)

    phone_number: Mapped[str | None] = mapped_column(String, 
                                                     nullable=True)

    profile_picture: Mapped[str] = mapped_column(String, 
                                                 nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), 
                                                 default=lambda: datetime.now(timezone.utc),
                                                 nullable=False)

    # Python Level Relationships to navigate

    student_profile: Mapped["StudentProfile | None"] = relationship(
        back_populates="user"
    )

    external_trainer_profile: Mapped["ExternalTrainerProfile | None"] = relationship(
        back_populates="user"
    )

    advisor_profile: Mapped["AdvisorProfile | None"] = relationship(
        back_populates="user"
    ) 
    
    user_roles: Mapped[list["UserRole"]] = relationship(
        back_populates="user",
        foreign_keys="UserRole.user_id",
    )

    roles_assigned: Mapped[list["UserRole"]] = relationship(
        back_populates="assigned_by_user",
        foreign_keys="UserRole.assigned_by",
    )

    received_trainer_invitations: Mapped[list["TrainerInvitation"]] = relationship(
        back_populates="invitee_user",
        foreign_keys="TrainerInvitation.invitee_user_id",
    )

    sent_trainer_invitations: Mapped[list["TrainerInvitation"]] = relationship(
        back_populates="invited_by_user",
        foreign_keys="TrainerInvitation.invited_by",
    )

    scopes: Mapped[list["Scope"]] = relationship(
        back_populates="user",
        foreign_keys="Scope.user_id"
    )

    scopes_granted: Mapped[list["Scope"]] = relationship(
        back_populates="granted_by_user",
        foreign_keys="Scope.granted_by"
    )

    announcement_permissions: Mapped[list["AnnouncementPermission"]] = relationship(
        back_populates="user",
        foreign_keys="AnnouncementPermission.user_id"
    )

    permissions_granted: Mapped[list["AnnouncementPermission"]] = relationship(
        back_populates="granted_by_user",
        foreign_keys="AnnouncementPermission.granted_by"
    )

    semesters_set: Mapped[list["Semester"]] = relationship(
        back_populates="set_by_user",
        foreign_keys="Semester.set_by"
    )

    sessions_created: Mapped[list["Session"]] = relationship(
        back_populates="created_by_user",
        foreign_keys="Session.created_by",
    )

    sessions_closed: Mapped[list["Session"]] = relationship(
        back_populates="closed_by_user",
        foreign_keys="Session.closed_by",
    )

    session_enrollments: Mapped[list["SessionEnrollment"]] = relationship(
    back_populates="student",
    foreign_keys="SessionEnrollment.student_id",
    )

    enrollment_decisions: Mapped[list["SessionEnrollment"]] = relationship(
        back_populates="decided_by_user",
        foreign_keys="SessionEnrollment.decided_by",
    )

    session_materials_created: Mapped[list["SessionMaterial"]] = relationship(
        back_populates="created_by_user",
        foreign_keys="SessionMaterial.created_by",
    )

    contests_created: Mapped[list["Contest"]] = relationship(
        back_populates="created_by_user",
        foreign_keys="Contest.created_by",
    )

    contest_standings: Mapped[list["ContestStanding"]] = relationship(
        back_populates="student",
        foreign_keys="ContestStanding.student_id",
    )

    registrations: Mapped[list["Registration"]] = relationship(
        back_populates="student",
        foreign_keys="Registration.student_id",
    )

    payments_marked: Mapped[list["Payment"]] = relationship(
        back_populates="marked_by_user",
        foreign_keys="Payment.marked_by",
    )

    payments_undone: Mapped[list["Payment"]] = relationship(
        back_populates="undone_by_user",
        foreign_keys="Payment.undone_by",
    )

    seminars_created: Mapped[list["Seminar"]] = relationship(
        back_populates="created_by_user",
        foreign_keys="Seminar.created_by",
    )

    ranking_entries: Mapped[list["RankingEntry"]] = relationship(
        back_populates="student",
        foreign_keys="RankingEntry.student_id",
    )

    hall_of_fame_entries: Mapped[list["HallOfFameEntry"]] = relationship(
        back_populates="user",
        foreign_keys="HallOfFameEntry.user_id",
    )

    hall_of_fame_entries_added: Mapped[list["HallOfFameEntry"]] = relationship(
        back_populates="added_by_user",
        foreign_keys="HallOfFameEntry.added_by",
    )

    bans: Mapped[list["Ban"]] = relationship(
        back_populates="student",
        foreign_keys="Ban.student_id",
    )

    bans_created: Mapped[list["Ban"]] = relationship(
        back_populates="created_by_user",
        foreign_keys="Ban.created_by",
    )

    bans_lifted: Mapped[list["Ban"]] = relationship(
        back_populates="lifted_by_user",
        foreign_keys="Ban.lifted_by",
    )

    ai_requests: Mapped[list["AIRequest"]] = relationship(
        back_populates="student",
        foreign_keys="AIRequest.student_id",
    )

    notifications: Mapped[list["Notification"]] = relationship(
        back_populates="recipient",
        foreign_keys="Notification.recipient_id",
    )

    announcements_created: Mapped[list["Announcement"]] = relationship(
        back_populates="created_by_user",
        foreign_keys="Announcement.created_by",
    )

    received_emails: Mapped[list["SentEmail"]] = relationship(
        back_populates="recipient",
        foreign_keys="SentEmail.recipient_id",
    )

    sent_emails: Mapped[list["SentEmail"]] = relationship(
        back_populates="sent_by_user",
        foreign_keys="SentEmail.sent_by",
    )

    mentions: Mapped[list["Mention"]] = relationship(
        back_populates="mentioned_user",
        foreign_keys="Mention.mentioned_user_id",
    )

    history_entries_created: Mapped[list["HistoryEntry"]] = relationship(
        back_populates="created_by_user",
        foreign_keys="HistoryEntry.created_by",
    )

    club_info_updates: Mapped[list["ClubInfo"]] = relationship(
        back_populates="updated_by_user",
        foreign_keys="ClubInfo.updated_by",
    )

    audit_logs: Mapped[list["AuditLog"]] = relationship(
        back_populates="actor",
        foreign_keys="AuditLog.actor_id",
    )