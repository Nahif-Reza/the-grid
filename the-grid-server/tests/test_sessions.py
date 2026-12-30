
from sqlalchemy import select

from app.models import Notification, SessionEnrollment
from app.models.enums import SessionEnrollmentStatus


def test_sessions(api, ids, new_session):
    def notes(who):
        with new_session() as s:
            return [
                (x.kind.value, x.type and x.type.value, x.message)
                for x in s.scalars(
                    select(Notification)
                    .where(Notification.recipient_id == ids[who])
                    .order_by(Notification.id)
                )
            ]

    session = lambda t="BEGINNER", nm="S": dict(
        type=t, name=nm, description="d", day_of_week="MONDAY", time="09:00", room="1", syllabus="s"
    )

    PATH = "/sessions"

    assert api("GET", PATH, 200, None)["total"] == 0
    api("POST", PATH, 409, "adv", session())

    semester_id = api(
        "POST", "/semesters", 201, "adv", dict(year=2026, semester_number=3, end_date="2099-01-01")
    )["id"]

    api("POST", PATH, 401, None, session())
    api("POST", PATH, 403, "exe", session())
    api("POST", PATH, 422, "adv", {**session(), "type": "X"})

    beginner = api("POST", PATH, 201, "man", session(nm="A"))
    intermediate = api("POST", PATH, 201, "adv", session("INTERMEDIATE", "B"))
    assert (
        beginner["semester_id"] == semester_id
        and beginner["created_by"]["name"] == "man"
        and beginner["trainers"] == []
    )

    beginner_url, intermediate_url = f"{PATH}/{beginner['id']}", f"{PATH}/{intermediate['id']}"

    api(
        "POST",
        "/scopes",
        201,
        "adv",
        dict(user_id=ids["tr"], role="TRAINER", target_type="SESSION", target_id=beginner["id"]),
    )

    api(
        "POST",
        "/scopes",
        201,
        "adv",
        dict(user_id=ids["tr2"], role="TRAINER", target_type="SESSION", target_id=intermediate["id"]),
    )

    api(
        "POST",
        "/scopes",
        201,
        "adv",
        dict(user_id=ids["exe"], role="EXECUTIVE", target_type="SESSION", target_id=intermediate["id"]),
    )

    listed = api("GET", PATH, 200, None)
    assert [(x["name"], [t["name"] for t in x["trainers"]]) for x in listed["items"]] == [
        ("A", ["tr"]),
        ("B", ["tr2"]),
    ]

    assert api("GET", PATH + "?type=BEGINNER&status=ACTIVE", 200, None)["total"] == 1
    assert api("GET", PATH + "?semester_id=99", 200, None)["total"] == 0
    api("GET", PATH + "?type=X", 422, None)

    assert api("GET", beginner_url, 200, None)["trainers"][0]["name"] == "tr"
    api("GET", PATH + "/99", 404, None)

    # enroll
    api("POST", beginner_url + "/enroll", 401, None)
    api("POST", beginner_url + "/enroll", 403, "tr")
    api("POST", beginner_url + "/enroll", 403, "ban")
    api("POST", PATH + "/99/enroll", 404, "s1")

    confirmed = api("POST", beginner_url + "/enroll", 201, "s1")
    assert confirmed["status"] == "CONFIRMED" and confirmed["student_id"] == "221s1"
    api("POST", beginner_url + "/enroll", 409, "s1")

    pending = api("POST", intermediate_url + "/enroll", 201, "s1")
    assert pending["status"] == "PENDING"
    api("POST", intermediate_url + "/enroll", 201, "s2")

    assert [x["id"] for x in api("GET", "/me/enrollments", 200, "s1")] == [pending["id"], confirmed["id"]]
    assert all(x["session_name"] for x in api("GET", "/me/enrollments", 200, "s1"))
    api("GET", "/me/enrollments", 403, "tr")

    for w, k in (
        ("adv", 200),
        ("man", 200),
        ("exe", 200),
        ("tr2", 200),
        ("ext", 200),
        ("tr", 403),
        ("s1", 403),
        (None, 401),
    ):
        api("GET", intermediate_url + "/enrollments", k, w)

    assert api("GET", intermediate_url + "/enrollments?status=PENDING&size=1", 200)["total"] == 2
    api("GET", beginner_url + "/enrollments", 403, "exe")

    # update
    api("PATCH", beginner_url, 401, None, {"room": "2"})
    api("PATCH", beginner_url, 403, "tr2", {"room": "2"})
    api("PATCH", beginner_url, 403, "ext", {"room": "2"})
    api("PATCH", beginner_url, 403, "exe", {"room": "2"})
    api("PATCH", beginner_url, 422, "tr", {"room": None})

    assert api("PATCH", beginner_url, 200, "tr", {"room": "2", "cover_photo": None})["room"] == "2"
    assert api("PATCH", beginner_url, 200, "tr", {})["trainers"]
    assert notes("s1") == [("ITEM_CHANGE", None, "A was updated")]
    assert notes("s2") == []

    # decide
    decide_url = f"/enrollments/{pending['id']}/decide"

    api("POST", decide_url, 403, "tr2", {"approve": True})
    api("POST", decide_url, 403, "s1", {"approve": True})
    api("POST", "/enrollments/99/decide", 404, "adv", {"approve": True})
    api("POST", f"/enrollments/{confirmed['id']}/decide", 409, "adv", {"approve": True})

    # materials: pending can't view
    api("GET", intermediate_url + "/materials", 403, "s1")

    r = api("POST", decide_url, 200, "exe", {"approve": False})
    assert r["status"] == "REJECTED" and r["decided_by"]["name"] == "exe"
    api("GET", intermediate_url + "/materials", 403, "s1")

    assert api("POST", decide_url, 200, "adv", {"approve": True})["status"] == "APPROVED"
    api("POST", decide_url, 409, "adv", {"approve": True})

    assert [x[1] for x in notes("s1")[1:]] == ["ENROLLMENT_REJECTED", "ENROLLMENT_APPROVED"]

    with new_session() as s:
        s.get(SessionEnrollment, pending["id"]).status = SessionEnrollmentStatus.PAUSED
        s.commit()

    api("POST", decide_url, 409, "adv", {"approve": True})
    api("GET", intermediate_url + "/materials", 403, "s1")

    with new_session() as s:
        s.get(SessionEnrollment, pending["id"]).status = SessionEnrollmentStatus.APPROVED
        s.commit()

    material = dict(kind="PROBLEM_LINK", title="t", content="https://x.com", description="d")

    api("POST", intermediate_url + "/materials", 403, "tr", material)
    api("POST", intermediate_url + "/materials", 403, "ext", material)
    api("POST", intermediate_url + "/materials", 403, "s1", material)
    api("POST", intermediate_url + "/materials", 422, "tr2", {**material, "content": "x"})

    added = api("POST", intermediate_url + "/materials", 201, "tr2", material)
    snippet = api(
        "POST",
        intermediate_url + "/materials",
        201,
        "exe",
        {**material, "kind": "CODE_SNIPPET", "content": "x=1"},
    )

    for w, k in (
        ("s1", 200),
        ("ext", 200),
        ("tr2", 200),
        ("exe", 200),
        ("man", 200),
        ("s2", 403),
        ("tr", 403),
        (None, 401),
    ):
        api("GET", intermediate_url + "/materials", k, w)

    material_url = f"/materials/{added['id']}"

    api("PATCH", material_url, 403, "exe", {"title": "n"})
    api("PATCH", material_url, 422, "tr2", {"content": "ftp"})
    assert api("PATCH", material_url, 200, "tr2", {"title": "n"})["title"] == "n"
    api("PATCH", material_url, 200, "man", {"content": "http://y"})
    api("PATCH", "/materials/99", 404, "adv", {})
    api("PATCH", f"/materials/{snippet['id']}", 200, "exe", {"content": "y"})

    api("DELETE", material_url, 403, "exe")
    api("DELETE", material_url, 401, None)

    scope_id = api("GET", f"/scopes?user_id={ids['tr2']}", 200)["items"][0]["id"]
    api("POST", f"/scopes/{scope_id}/remove", 200)

    api("DELETE", material_url, 403, "tr2")
    assert api("GET", intermediate_url, 200, None)["trainers"] == []
    api("DELETE", material_url, 204, "man")
    api("DELETE", material_url, 404, "man")
    api("DELETE", f"/materials/{snippet['id']}", 204, "exe")

    # close, then semester switch and back
    api("POST", beginner_url + "/close", 403, "tr")
    api("POST", beginner_url + "/close", 401, None)
    z = api("POST", beginner_url + "/close", 200, "man")
    assert z["status"] == "CLOSED" and z["closed_by"]["name"] == "man" and z["closed_at"]

    api("POST", beginner_url + "/close", 409, "man")
    api("POST", beginner_url + "/enroll", 409, "s2")
    assert notes("s1")[-1][2] == "A was closed"

    api("POST", "/semesters", 201, "adv", dict(year=2027, semester_number=1, end_date="2099-01-01"))
    assert api("GET", PATH, 200, None)["total"] == 0
    assert api("GET", intermediate_url, 200, None)["status"] == "CLOSED"

    api("POST", f"/semesters/{semester_id}/set-current", 200)
    assert (
        api("GET", beginner_url, 200, None)["status"] == "CLOSED"
        and api("GET", intermediate_url, 200, None)["status"] == "ACTIVE"
    )
