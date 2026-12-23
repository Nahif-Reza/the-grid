from datetime import date, datetime, time, timedelta, timezone

from app.models import Semester
from app.models import Session as ClubSession
from app.models.enums import DayOfWeek, SessionType


def in_days(days: float) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def add_semester(s) -> None:
    """The current semester, with id 1."""
    s.add(Semester(year=2026, semester_number=3, end_date=date(2099, 1, 1), is_current=True, set_by=1))
    s.flush()


def add_session(s, name: str, type: SessionType = SessionType.BEGINNER, semester_id: int = 1, **fields) -> int:
    row = ClubSession(
        semester_id=semester_id, type=type, name=name, description="d", day_of_week=DayOfWeek.MONDAY, time=time(9),
        room="1", syllabus="s", created_by=1, **fields,
    )
    s.add(row)
    s.flush()
    return row.id


def internal_contest(title="C", start_in_days=5, **fields) -> dict:
    """The body of POST /contests. It lasts a day, and registration closes a day before it starts."""
    return {
        "category": "INTERNAL", "title": title, "description": "d", "internal_type": "WEEKLY", "judge": "CODEFORCES",
        "link": "https://cf.com/1", "password": "SECRET", "start_time": in_days(start_in_days),
        "end_time": in_days(start_in_days + 1), "registration_deadline": in_days(start_in_days - 1),
        "fee_type": "FREE",
        "registration_form": {"fields": [
            {"label": "Size", "field_type": "SELECTION", "options": ["S", "M"]},
            {"label": "Note", "field_type": "TEXT_BOX"},
        ]},
        **fields,
    }


def external_contest(title="X", in_days=30, **fields) -> dict:
    return {
        "category": "EXTERNAL", "title": title, "description": "d", "host_university": "BUET",
        "contest_date": (date.today() + timedelta(days=in_days)).isoformat(),
        "links": [{"label": "Site", "url": "https://buet.edu"}], **fields,
    }


# Extra fields for internal_contest()
PAID = {
    "fee_type": "PAID", "payment_method": "HYBRID", "amount": "200.00", "offline_payment_date": "2099-01-01",
    "offline_payment_place": "Lab", "payment_deadline": in_days(3),
}
