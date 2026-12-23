from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select

from app.models import Ban, Contest, Notification, Registration, Seminar, SessionEnrollment
from app.models.enums import (
    ContestCategory,
    RegistrationFormItemType,
    RegistrationStatus,
    SessionEnrollmentStatus,
    SessionType,
)
from tests.helpers import add_semester, add_session


def test_bans(api, ids, new_session):
    now = datetime.now(timezone.utc)

    today = date.today()
    on_day = lambda n: (today + timedelta(days=n)).isoformat()

    RS, ES = RegistrationStatus, SessionEnrollmentStatus

    with new_session() as s:
        add_semester(s)
        for nm, t in (("beg", "BEGINNER"), ("ap", "INTERMEDIATE"), ("pe", "ADVANCED"), ("re", "ADVANCED")):
            session_id = add_session(s, nm, SessionType[t])
            st = {"beg": "CONFIRMED", "ap": "APPROVED", "pe": "PENDING", "re": "REJECTED"}[nm]
            dec = now if nm in ("ap", "re") else None
            for w in ("s1", "s2"):
                s.add(
                    SessionEnrollment(
                        session_id=session_id,
                        student_id=ids[w],
                        status=ES[st],
                        decided_at=dec,
                        decided_by=dec and 1,
                    )
                )
        for ti, d in (("cur", 5), ("old", -5)):
            s.add(
                Contest(
                    category=ContestCategory.INTERNAL,
                    title=ti,
                    description="d",
                    created_by=1,
                    start_time=now + timedelta(days=d),
                    end_time=now + timedelta(days=d, hours=2),
                )
            )
        for d in (5, -5):
            s.add(
                Seminar(
                    title="s",
                    description="d",
                    start_time=now + timedelta(days=d),
                    room="1",
                    speaker="x",
                    created_by=1,
                )
            )
        s.flush()
        for it in ("CONTEST", "SEMINAR"):
            for i in (1, 2):
                for w in ("s1", "s2"):
                    s.add(
                        Registration(
                            item_type=RegistrationFormItemType[it],
                            item_id=i,
                            student_id=ids[w],
                            status=RS.REGISTERED,
                        )
                    )
        s.commit()

    def state(w):
        with new_session() as s:
            return [
                r.status.value
                for r in s.scalars(
                    select(Registration).where(Registration.student_id == ids[w]).order_by(Registration.id)
                )
            ], [
                r.status.value
                for r in s.scalars(
                    select(SessionEnrollment)
                    .where(SessionEnrollment.student_id == ids[w])
                    .order_by(SessionEnrollment.id)
                )
            ]

    def notes(w):
        with new_session() as s:
            return [
                n.type.value
                for n in s.scalars(
                    select(Notification).where(Notification.recipient_id == ids[w]).order_by(Notification.id)
                )
            ]

    ban = lambda w="s1", a=0, b=5: dict(
        student_id=ids[w], reason="cheat", start_date=on_day(a), end_date=on_day(b)
    )

    before = state("s1")
    api("GET", "/sessions/1/materials", 200, "s1")

    api("POST", "/bans", 401, None, ban())
    api("POST", "/bans", 403, "exe", ban())
    api("POST", "/bans", 409, "adv", ban("ext"))
    api("POST", "/bans", 404, "adv", {**ban(), "student_id": 99})
    api("POST", "/bans", 422, "adv", ban(b=0))
    api("POST", "/bans", 422, "adv", ban(a=2))
    api("POST", "/bans", 422, "adv", {**ban(), "reason": ""})

    b = api("POST", "/bans", 201, "man", ban(a=-1))
    assert b["status"] == "ACTIVE" and b["created_by"]["name"] == "man" and b["lifted_by"] is None

    assert state("s1") == (
        ["PAUSED", "REGISTERED", "PAUSED", "REGISTERED"],
        ["PAUSED", "PAUSED", "PAUSED", "REJECTED"],
    ), state("s1")
    assert state("s2") == before

    api("POST", "/bans", 409, "adv", ban())
    assert state("s1")[0][0] == "PAUSED"
    assert notes("s1") == ["BAN"]

    api("GET", "/sessions/1/materials", 403, "s1")
    api("POST", "/sessions/1/enroll", 403, "s1")
    assert api("GET", "/me", 200, "s1")["is_banned"]

    # visibility ("ban" was banned directly in the setup)
    public = api("GET", "/hall-of-shame", 200, None)
    assert sorted(x["student_name"] for x in public) == ["ban", "s1"] and set(public[0]) == {
        "id",
        "student_name",
        "start_date",
    }

    ban_url = f"/bans/{b['id']}"
    api("GET", ban_url, 401, None)
    api("GET", ban_url, 403, "s2")
    api("GET", ban_url, 403, "exe")
    assert api("GET", ban_url, 200, "s1")["reason"] == "cheat"
    api("GET", ban_url, 200, "adv")
    api("GET", "/bans/99", 404, "adv")

    api("GET", "/bans", 403, "s1")
    assert api("GET", "/bans?size=1", 200)["total"] == 2
    assert api("GET", f"/bans?student_id={ids['s1']}&status=ACTIVE", 200)["total"] == 1
    api("GET", "/bans?status=X", 422)

    assert len(api("GET", "/me/bans", 200, "s1")) == 1
    assert api("GET", "/me/bans", 200, "s2") == []
    api("GET", "/me/bans", 403, "ext")

    # lift restores everything
    api("POST", ban_url + "/lift", 401, None)
    api("POST", ban_url + "/lift", 403, "s1")
    api("POST", "/bans/99/lift", 404)
    z = api("POST", ban_url + "/lift", 200, "adv")
    assert z["status"] == "LIFTED_EARLY" and z["lifted_by"]["name"] == "adv" and z["lifted_at"]

    assert state("s1") == before
    api("POST", ban_url + "/lift", 409)
    assert notes("s1") == ["BAN", "UNBAN"]
    assert not api("GET", "/me", 200, "s1")["is_banned"]
    assert [x["student_name"] for x in api("GET", "/hall-of-shame", 200, None)] == ["ban"]

    assert len(api("GET", "/me/bans", 200, "s1")) == 1

    # expired but still ACTIVE, because the daily job hasn't run
    b = api("POST", "/bans", 201, "adv", ban())

    with new_session() as s:
        x = s.get(Ban, b["id"])
        x.start_date = today - timedelta(days=9)
        x.end_date = today - timedelta(days=1)
        s.commit()

    assert len(api("GET", "/hall-of-shame", 200, None)) == 1

    n = api("POST", "/bans", 201, "adv", ban())
    assert [x["status"] for x in api("GET", "/me/bans", 200, "s1")] == ["ACTIVE", "LIFTED_EARLY", "ENDED"]
    assert state("s1")[0][0] == "PAUSED"

    api("POST", f"/bans/{n['id']}/lift", 200)
    assert state("s1") == before
