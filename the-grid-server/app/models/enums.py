from enum import Enum


class Gender(Enum):
    MALE = "MALE"
    FEMALE = "FEMALE"


class Role(Enum):
    STUDENT = "STUDENT"
    ADVISOR = "ADVISOR"
    MANAGER = "MANAGER"
    EXECUTIVE = "EXECUTIVE"
    TRAINER = "TRAINER"


class TrainerType(Enum):
    INTERNAL = "INTERNAL"
    EXTERNAL = "EXTERNAL"    


class TrainerInvitationStatus(Enum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    DECLINED = "DECLINED"
    EXPIRED = "EXPIRED"


class ScopeRole(Enum):
    EXECUTIVE = "EXECUTIVE"
    TRAINER = "TRAINER"


class ScopeTargetType(Enum):
    SESSION = "SESSION"
    CONTEST = "CONTEST"
    SEMINAR = "SEMINAR"


class SessionType(Enum):
    BEGINNER = "BEGINNER"
    INTERMEDIATE = "INTERMEDIATE"
    ADVANCED = "ADVANCED"


class SessionStatus(Enum):
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"


class DayOfWeek(Enum):
    MONDAY = "MONDAY"
    TUESDAY = "TUESDAY"
    WEDNESDAY = "WEDNESDAY"
    THURSDAY = "THURSDAY"
    FRIDAY = "FRIDAY"
    SATURDAY = "SATURDAY"
    SUNDAY = "SUNDAY"



class SessionEnrollmentStatus(Enum):
    CONFIRMED = "CONFIRMED"
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    PAUSED = "PAUSED"


class SessionMaterialKind(Enum):
    DOCUMENT = "DOCUMENT"
    CODE_SNIPPET = "CODE_SNIPPET"
    PROBLEM_LINK = "PROBLEM_LINK"
    OTHER = "OTHER"


class ContestCategory(Enum):
    INTERNAL = "INTERNAL"
    EXTERNAL = "EXTERNAL"


class InternalContestType(Enum):
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"
    BATTLE_OF_INTELLECTS = "BATTLE_OF_INTELLECTS"
    SELECTION = "SELECTION"
    SESSION_SPECIFIC = "SESSION_SPECIFIC"
    LONG = "LONG"


class ContestJudge(Enum):
    CODEFORCES = "CODEFORCES"
    VJUDGE = "VJUDGE"


class ContestFeeType(Enum):
    FREE = "FREE"
    PAID = "PAID"


class ContestPaymentMethod(Enum):
    ONLINE = "ONLINE"
    OFFLINE = "OFFLINE"
    HYBRID = "HYBRID"


class RegistrationFormItemType(Enum):
    CONTEST = "CONTEST"
    SEMINAR = "SEMINAR"


class FormFieldType(Enum):
    TEXT_BOX = "TEXT_BOX"
    CHECKBOX = "CHECKBOX"
    SELECTION = "SELECTION"


class RegistrationStatus(Enum):
    REGISTERED = "REGISTERED"
    CANCELLED = "CANCELLED"
    PAUSED = "PAUSED"


class RegistrationPaymentStatus(Enum):
    UNPAID = "UNPAID"
    PAID = "PAID"


class PaymentMethod(Enum):
    ONLINE = "ONLINE"
    OFFLINE = "OFFLINE"


class PaymentStatus(Enum):
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    UNDONE = "UNDONE"


class RankingCategory(Enum):
    TOP_SOLVER = "TOP_SOLVER"
    TOP_CONTESTANT = "TOP_CONTESTANT"


class RankingSubcategory(Enum):
    FRESHER = "FRESHER"
    FEMALE = "FEMALE"
    GENERAL = "GENERAL"


class BanStatus(Enum):
    ACTIVE = "ACTIVE"
    ENDED = "ENDED"
    LIFTED_EARLY = "LIFTED_EARLY"


class AIRequestType(Enum):
    INSIGHTS = "INSIGHTS"
    TOPIC_SUGGESTION = "TOPIC_SUGGESTION"


class NotificationKind(Enum):
    ITEM_CHANGE = "ITEM_CHANGE"
    PERSONAL = "PERSONAL"


class NotificationType(Enum):
    BAN = "BAN"
    UNBAN = "UNBAN"
    MENTION = "MENTION"
    PAYMENT_RECEIVED = "PAYMENT_RECEIVED"
    EVENT_REMINDER = "EVENT_REMINDER"
    REGISTRATION_CONFIRMED = "REGISTRATION_CONFIRMED"
    ENROLLMENT_APPROVED = "ENROLLMENT_APPROVED"
    ENROLLMENT_REJECTED = "ENROLLMENT_REJECTED"


class NotificationReadState(Enum):
    READ = "READ"
    UNREAD = "UNREAD"


class NotificationItemType(Enum):
    CONTEST = "CONTEST"
    SEMINAR = "SEMINAR"
    SESSION = "SESSION"
    ANNOUNCEMENT = "ANNOUNCEMENT"


class EmailItemType(Enum):
    """Items an ITEM_EMAIL announcement or a sent email can be about."""
    CONTEST = "CONTEST"
    SEMINAR = "SEMINAR"
    SESSION = "SESSION"


class AnnouncementKind(Enum):
    GLOBAL_IN_APP = "GLOBAL_IN_APP"
    GLOBAL_EMAIL = "GLOBAL_EMAIL"
    ITEM_EMAIL = "ITEM_EMAIL"


class EmailType(Enum):
    MANUAL = "MANUAL"
    SYSTEM_GENERATED = "SYSTEM_GENERATED"


class SystemEmailKind(Enum):
    CONTEST_PASSWORD = "CONTEST_PASSWORD"
    RULE_BOOK = "RULE_BOOK"


class MentionSourceType(Enum):
    ANNOUNCEMENT = "ANNOUNCEMENT"
    SESSION = "SESSION"
    CONTEST = "CONTEST"
    SEMINAR = "SEMINAR"
    SESSION_MATERIAL = "SESSION_MATERIAL"
    HISTORY_ENTRY = "HISTORY_ENTRY"
    HALL_OF_FAME_ENTRY = "HALL_OF_FAME_ENTRY"
    BAN = "BAN"
    CLUB_INFO = "CLUB_INFO"


class HistoryEntryType(Enum):
    ICPC = "ICPC"
    IUPC = "IUPC"


class AuditAction(Enum):
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
