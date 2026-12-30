"""The scheduled jobs. Each one runs twice, because a second run must change nothing."""
import os
import smtplib
from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import func, select

from app.config import BANGLADESH, settings
from app.core import codeforces, vjudge
from app.models import (
    Ban, Contest, ContestStanding, MonthlyRanking, Notification, Registration, Scope, Seminar, Semester, SentEmail,
    SessionEnrollment, StudentProfile, TrainerInvitation, User, UserRole,
)
from app.models import Session as ClubSession
from app.models.enums import (
    BanStatus, ContestCategory, ContestFeeType, ContestJudge, Gender, NotificationType, RegistrationFormItemType,
    RegistrationPaymentStatus, RegistrationStatus, Role, ScopeRole, ScopeTargetType, SessionEnrollmentStatus,
    SessionStatus, TrainerInvitationStatus,
)
from app.services import rankings
from app.services.bans import end_expired_bans
from app.services.reminders import send_contest_passwords, send_event_reminders
from app.services.scopes import remove_expired_scopes
from app.services.semesters import close_ended_sessions
from app.services.standings import sync_standings
from app.services.trainer_invitations import expire_invitations
from tests.helpers import add_semester, add_session


@pytest.fixture
def run_twice(new_session):
    def run(job):
        for _ in range(2):
            with new_session() as s:
                job(s)

    return run


def ago(**time) -> datetime:
    return datetime.now(timezone.utc) - timedelta(**time)


def add_contest(s, start: datetime, end: datetime, **fields) -> int:
    contest = Contest(**{
        "category": ContestCategory.INTERNAL, "title": "C", "description": "d", "created_by": 1,
        "judge": ContestJudge.CODEFORCES, "link": "https://codeforces.com/contest/7", "password": "SECRET",
        "fee_type": ContestFeeType.FREE, "is_published": True, "start_time": start, "end_time": end, **fields,
    })
    s.add(contest)
    s.flush()
    return contest.id


def register(s, item_id: int, student_id: int, status="REGISTERED", paid=None, item_type="CONTEST") -> None:
    s.add(Registration(
        item_type=RegistrationFormItemType[item_type], item_id=item_id, student_id=student_id,
        status=RegistrationStatus[status], payment_status=paid and RegistrationPaymentStatus[paid],
    ))


def set_handles(s, ids: dict, column: str, **handles) -> None:
    for name, handle in handles.items():
        setattr(s.get(StudentProfile, ids[name]), column, handle)


class FakeResponse:
    status_code = 200

    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        pass

    def json(self):
        if self.data is None:
            raise ValueError
        return self.data


# Expiry and closing

def test_end_expired_bans(run_twice, new_session, ids):
    with new_session() as s:
        add_semester(s)
        session_id = add_session(s, "A")
        s.add(SessionEnrollment(
            session_id=session_id, student_id=ids["s1"], status=SessionEnrollmentStatus.PAUSED,
        ))
        s.add(Ban(
            student_id=ids["s1"], reason="r", created_by=1, status=BanStatus.ACTIVE,
            start_date=date.today() - timedelta(days=5), end_date=date.today() - timedelta(days=1),
        ))
        s.commit()
    run_twice(end_expired_bans)
    with new_session() as s:
        statuses = dict(s.execute(select(Ban.student_id, Ban.status)).all())
        assert statuses == {ids["s1"]: BanStatus.ENDED, ids["ban"]: BanStatus.ACTIVE}
        assert s.scalar(select(SessionEnrollment.status)) == SessionEnrollmentStatus.CONFIRMED
        assert s.scalars(select(Notification.message)).all() == ["Your ban is over"]


def test_remove_expired_scopes(run_twice, new_session, ids):
    with new_session() as s:
        for target_id, expires_at in ((1, ago(minutes=1)), (2, ago(minutes=-5)), (3, None)):
            s.add(Scope(
                user_id=ids["exe"], role=ScopeRole.EXECUTIVE, target_type=ScopeTargetType.CONTEST,
                target_id=target_id, granted_by=1, expires_at=expires_at,
            ))
        s.commit()
    run_twice(remove_expired_scopes)
    with new_session() as s:
        assert s.scalars(select(Scope.target_id).where(Scope.removed_at.is_not(None))).all() == [1]


def test_expire_invitations(run_twice, new_session, ids):
    Status = TrainerInvitationStatus
    with new_session() as s:
        for name, status, expires_at in (
            ("s1", Status.PENDING, ago(minutes=1)), ("s2", Status.PENDING, ago(days=-1)),
            ("s3", Status.DECLINED, ago(minutes=1)),
        ):
            s.add(TrainerInvitation(
                invitee_user_id=ids[name], invited_by=1, status=status, expires_at=expires_at,
            ))
        s.commit()
    run_twice(expire_invitations)
    with new_session() as s:
        statuses = s.scalars(select(TrainerInvitation.status).order_by(TrainerInvitation.id)).all()
        assert statuses == [Status.EXPIRED, Status.PENDING, Status.DECLINED]


def test_close_ended_sessions(run_twice, new_session, api):
    with new_session() as s:
        add_semester(s)
        add_session(s, "auto")
        add_session(s, "forced", status=SessionStatus.CLOSED, closed_at=ago(days=1), closed_by=1)
        s.commit()

    def statuses():
        with new_session() as s:
            return {row.name: row.status.value for row in s.scalars(select(ClubSession))}

    run_twice(close_ended_sessions)
    assert statuses() == {"auto": "ACTIVE", "forced": "CLOSED"}

    with new_session() as s:
        s.get(Semester, 1).end_date = date.today()
        s.commit()
    run_twice(close_ended_sessions)
    assert statuses() == {"auto": "CLOSED", "forced": "CLOSED"}

    # Extending the semester is the way back.
    api("PATCH", "/semesters/1", 200, "adv", {"end_date": "2099-01-01"})
    assert statuses() == {"auto": "ACTIVE", "forced": "CLOSED"}


# Reminders and passwords

def test_event_reminders(run_twice, new_session, ids):
    with new_session() as s:
        soon = add_contest(s, ago(hours=-5), ago(hours=-7), title="Soon")
        later = add_contest(s, ago(hours=-30), ago(hours=-32), title="Later")
        started = add_contest(s, ago(hours=1), ago(hours=-1), title="Started")
        seminar = Seminar(
            title="Sem", description="d", start_time=ago(hours=-3), room="1", speaker="x", created_by=1,
        )
        s.add(seminar)
        s.flush()
        for contest_id in (soon, later, started):
            register(s, contest_id, ids["s1"])
        register(s, soon, ids["s2"], "CANCELLED")
        register(s, seminar.id, ids["s2"], item_type="SEMINAR")
        s.commit()
        soon_start = s.get(Contest, soon).start_time.astimezone(BANGLADESH)
    run_twice(send_event_reminders)
    with new_session() as s:
        rows = s.scalars(select(Notification).order_by(Notification.id)).all()
        assert [(n.recipient_id, n.type, n.item_type.value) for n in rows] == [
            (ids["s1"], NotificationType.EVENT_REMINDER, "CONTEST"),
            (ids["s2"], NotificationType.EVENT_REMINDER, "SEMINAR"),
        ]
        assert rows[0].message == f"Soon starts on {soon_start:%d %B at %I:%M %p}"


def test_contest_passwords(run_twice, new_session, ids, monkeypatch):
    sent = []

    class FakeGmail:
        def __init__(self, *_, **__):
            pass

        def login(self, *_):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def send_message(self, message):
            sent.append((message["To"], message["Subject"], message.get_content()))

    monkeypatch.setattr(smtplib, "SMTP_SSL", FakeGmail)
    with new_session() as s:
        free = add_contest(s, ago(minutes=-8), ago(hours=-2), title="Free")
        paid = add_contest(s, ago(minutes=-8), ago(hours=-2), title="Paid", fee_type=ContestFeeType.PAID)
        others = [
            add_contest(s, ago(minutes=-20), ago(hours=-2), title="Too early"),
            add_contest(s, ago(hours=2), ago(hours=1), title="Over"),
            add_contest(s, ago(minutes=-8), ago(hours=-2), title="No password", password=None),
            add_contest(s, ago(minutes=-8), ago(hours=-2), title="Draft", is_published=False),
        ]
        for contest_id in (free, *others):
            register(s, contest_id, ids["s1"])
        register(s, free, ids["s2"], "CANCELLED")
        register(s, paid, ids["s1"], paid="PAID")
        register(s, paid, ids["s2"], paid="UNPAID")
        s.commit()
    run_twice(send_contest_passwords)
    assert [mail[:2] for mail in sent] == [
        ("s1@x.com", "Password for Free"), ("s1@x.com", "Password for Paid"),
    ]
    assert sent[0][2].startswith("Dear User,\n") and "is: SECRET\n" in sent[0][2]

    # Someone who pays late still gets it, and nobody gets it twice.
    with new_session() as s:
        s.scalar(select(Registration).where(
            Registration.item_id == paid, Registration.student_id == ids["s2"],
        )).payment_status = RegistrationPaymentStatus.PAID
        s.commit()
    run_twice(send_contest_passwords)
    assert [mail[0] for mail in sent[2:]] == ["s2@x.com"]
    with new_session() as s:
        logs = s.scalars(select(SentEmail)).all()
        assert len(logs) == 3 and all(log.sent_by is None for log in logs)


# Standings

def codeforces_row(handle, rank, *points):
    return {
        "party": {"members": [{"handle": handle}]}, "rank": rank, "penalty": 10 * rank,
        "problemResults": [
            {"points": p, "rejectedAttemptCount": 1, **({"bestSubmissionTimeSeconds": 60} if p else {})}
            for p in points
        ],
    }


def test_codeforces_standings(run_twice, new_session, ids, api, monkeypatch):
    calls = []
    rows = [
        codeforces_row("stranger", 1, 1.0, 1.0), codeforces_row("CF1", 5, 1.0, 1.0),
        codeforces_row("cf2", 9, 1.0, 0.0), codeforces_row("cf3", 9, 0.0, 1.0),
    ]
    reply = {"status": "OK", "result": {"problems": [{"index": "A"}, {"index": "B"}], "rows": rows}}

    def get(url, params, timeout):
        calls.append(params)
        return FakeResponse(reply)

    monkeypatch.setattr(codeforces.requests, "get", get)
    with new_session() as s:
        set_handles(s, ids, "codeforces_handle", s1="cf1", s2="cf2", s3="cf3", s4="stranger")
        running = add_contest(s, ago(hours=1), ago(hours=-1))
        add_contest(s, ago(hours=-1), ago(hours=-2))  # hasn't started
        add_contest(s, ago(days=3), ago(days=2))  # too old
        add_contest(s, ago(hours=1), ago(hours=-1), link="https://codeforces.com/")  # must not stop the others
        for name in ("s1", "s2", "s3"):
            register(s, running, ids[name])
        s.commit()
    run_twice(sync_standings)
    assert calls == [{"contestId": 7}] * 2  # still running, so it is updated every time

    standings = api("GET", f"/contests/{running}/standings", 200, None)
    assert [(r["rank"], r["student"]["name"], r["problems_solved"], r["penalty"]) for r in standings] == [
        (1, "s1", 2, 50), (2, "s2", 1, 90), (2, "s3", 1, 90),
    ]
    assert standings[1]["details"] == [
        {"problem": "A", "solved": True, "wrong_tries": 1, "time": 60},
        {"problem": "B", "solved": False, "wrong_tries": 1, "time": None},
    ]

    # An empty or failed answer keeps the old rows.
    reply["result"]["rows"] = []
    run_twice(sync_standings)
    reply["status"] = "FAILED"
    run_twice(sync_standings)
    assert len(api("GET", f"/contests/{running}/standings", 200, None)) == 3

    # After it ends, one more update and then none.
    reply["status"] = "OK"
    reply["result"]["rows"] = rows
    with new_session() as s:
        s.get(Contest, running).end_time = ago(minutes=30)
        s.query(ContestStanding).update({"synced_at": ago(minutes=40)})
        s.commit()
    calls.clear()
    run_twice(sync_standings)
    assert len(calls) == 1


def test_codeforces_group_contests_are_signed(monkeypatch):
    calls = []
    monkeypatch.setattr(codeforces.requests, "get", lambda url, params, timeout: calls.append(params) or FakeResponse(
        {"status": "OK", "result": {"problems": [], "rows": []}}
    ))
    with pytest.raises(codeforces.CodeforcesError):
        codeforces.get_standings(500_000)
    monkeypatch.setattr(settings, "codeforces_api_key", "KEY")
    monkeypatch.setattr(settings, "codeforces_api_secret", "SECRET")
    codeforces.get_standings(500_000)
    assert calls[0]["apiKey"] == "KEY" and len(calls[0]["apiSig"]) == 6 + 128 and "SECRET" not in str(calls)


def test_vjudge_standings(run_twice, new_session, ids, api, monkeypatch):
    data = {
        "length": 7_200_000,
        "participants": {"1": {"name": "Vj1"}, "2": {"name": "vj2"}, "3": {"name": "stranger"}},
        # participant, problem, accepted, seconds: not in order, and with the extra columns some contests have
        "submissions": [
            [1, 0, 1, 600], [1, 0, 0, 300], [1, 0, 0, 700], [1, 27, 0, 900, 0.0, 10.0],
            [2, 0, 1, 1200], [2, 1, 1, 9000],  # the last one is after the end
        ],
    }
    monkeypatch.setattr(vjudge.requests, "get", lambda url, timeout: FakeResponse(data))
    with new_session() as s:
        set_handles(s, ids, "vjudge_handle", s1="vj1", s2="vj2")
        contest_id = add_contest(
            s, ago(hours=1), ago(hours=-1), judge=ContestJudge.VJUDGE, link="https://vjudge.net/contest/5#rank",
        )
        register(s, contest_id, ids["s1"])
        register(s, contest_id, ids["s2"])
        s.commit()
    run_twice(sync_standings)
    standings = api("GET", f"/contests/{contest_id}/standings", 200, None)
    assert [(r["rank"], r["student"]["name"], r["problems_solved"], r["penalty"]) for r in standings] == [
        (1, "s2", 1, 20), (2, "s1", 1, 30),
    ]
    assert [(d["problem"], d["wrong_tries"]) for d in standings[1]["details"]] == [("A", 1), ("AB", 1)]

    monkeypatch.setattr(vjudge.requests, "get", lambda url, timeout: FakeResponse(None))
    with pytest.raises(vjudge.VjudgeError):
        vjudge.get_standings(5)


# Monthly ranking

def test_monthly_ranking(run_twice, new_session, ids, api, monkeypatch):
    monkeypatch.setattr(rankings, "_PAUSE", 0)
    end = datetime.now(BANGLADESH).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    last_month = end - timedelta(days=2)
    inside, before, after = (int(t.timestamp()) for t in (last_month, end - timedelta(days=40), end))

    def solve(problem_id, when, rating=1000, verdict="OK"):
        problem = {"contestId": problem_id, "index": "A", **({"rating": rating} if rating else {})}
        return {"verdict": verdict, "creationTimeSeconds": when, "problem": problem}

    # Everyone solves as many 1000-rated problems as their number, so 7 is the best.
    handles = {f"h{n}": [solve(i, inside) for i in range(n)] for n in range(1, 8)}
    handles["h7"] += [solve(0, inside)]  # solved again
    handles["h1"] = [
        solve(1, after), solve(2, inside), solve(2, before),  # solved before last month, so it doesn't count
        solve(3, inside, verdict="WRONG_ANSWER"), solve(4, inside, rating=None),
    ]
    ratings = {"h7": [(1500, 1400, inside)], "h2": [(1500, 1550, inside), (1550, 1560, inside), (0, 900, before)]}
    down = [False]

    def get(url, params, timeout):
        handle = params["handle"]
        if down[0]:
            raise codeforces.requests.ConnectionError
        if handle == "wrong":
            return FakeResponse({"status": "FAILED", "comment": "handle: User with handle wrong not found"})
        if url.endswith("user.status"):
            return FakeResponse({"status": "OK", "result": handles[handle]})
        return FakeResponse({"status": "OK", "result": [
            {"oldRating": old, "newRating": new, "ratingUpdateTimeSeconds": when}
            for old, new, when in ratings.get(handle, [])
        ]})

    monkeypatch.setattr(codeforces.requests, "get", get)

    # name, handle, gender, student ID. The current semester is 263, so 261 to 263 are Freshers.
    people = [
        ("top", "h7", Gender.FEMALE, "2631"), ("second", "h6", Gender.MALE, "2011"), ("third", "h5", Gender.MALE, "2012"),
        ("fresh woman", "h4", Gender.FEMALE, "2611"), ("woman", "h3", Gender.FEMALE, "2531"),
        ("man", "h2", Gender.MALE, "2532"), ("fresh man", "h1", Gender.MALE, "2621"),
        ("typo", "wrong", Gender.MALE, "2622"),
    ]
    run_twice(rankings.publish_monthly_ranking)  # nobody has a handle yet
    with new_session() as s:
        assert s.scalar(select(func.count()).select_from(MonthlyRanking)) == 0
        add_semester(s)
        for name, handle, gender, student_id in people:
            user = User(email=f"{handle}@x.com", name=name, gender=gender, profile_picture="p")
            user.user_roles.append(UserRole(role=Role.STUDENT))
            user.student_profile = StudentProfile(student_id=student_id, codeforces_handle=handle)
            s.add(user)
        set_handles(s, ids, "codeforces_handle", ban="banned")  # get() has no answer for this one
        s.commit()

    # If Codeforces is down, nothing is published and the next run tries again.
    down[0] = True
    with pytest.raises(codeforces.CodeforcesError), new_session() as s:
        rankings.publish_monthly_ranking(s)
    down[0] = False
    run_twice(rankings.publish_monthly_ranking)

    assert api("GET", "/rankings", 200, None)["total"] == 1
    ranking = api("GET", f"/rankings/{last_month.year}/{last_month.month}", 200, None)
    entries = [
        (e["category"], e["subcategory"], e["position"], e["student"]["name"], float(e["score"]))
        for e in ranking["entries"]
    ]
    assert entries == [
        ("TOP_SOLVER", "FRESHER", 1, "fresh woman", 40), ("TOP_SOLVER", "FRESHER", 2, "fresh man", 8),
        ("TOP_SOLVER", "FEMALE", 1, "woman", 30),
        ("TOP_SOLVER", "GENERAL", 1, "top", 70), ("TOP_SOLVER", "GENERAL", 2, "second", 60),
        ("TOP_SOLVER", "GENERAL", 3, "third", 50),
        ("TOP_CONTESTANT", "GENERAL", 1, "man", 60),
    ]


# The script

@pytest.mark.skipif(not os.environ.get("TEST_DATABASE_URL"), reason="needs Postgres")
def test_run_jobs_skips_a_running_job_and_survives_a_broken_one(new_session, monkeypatch):
    from scripts import run_jobs

    monkeypatch.setattr(run_jobs, "SessionLocal", new_session)
    ran = []

    def broken(db):
        raise RuntimeError

    def slow(db):
        ran.append("slow")
        run_jobs.run(slow)  # the next run starts while this one is busy

    monkeypatch.setattr(run_jobs, "JOBS", [broken, slow])
    run_jobs.main()
    run_jobs.main()  # the lock was given back
    assert ran == ["slow", "slow"]
