from datetime import date, datetime, timezone
from unittest.mock import patch

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.models import Semester, User
from app.models import Session as ClubSession
from app.models.enums import SessionStatus
from app.schemas.semesters import SemesterCreate
from app.services import semesters
from tests.helpers import add_session


def test_semesters(api, new_session):
    semester = lambda y, n, d="2099-01-01": {"year": y, "semester_number": n, "end_date": d}

    PATH = "/semesters"

    api("GET", PATH + "/current", 404, None)
    api("GET", PATH, 401, None)
    api("POST", PATH, 401, None, semester(2026, 3))
    api("POST", PATH, 403, "s1", semester(2026, 3))

    fall = api("POST", PATH, 201, "man", semester(2026, 3))
    assert fall["is_current"] and fall["name"] == "Fall 2026" and fall["set_by"]["name"] == "man"

    api("POST", PATH, 409, "adv", semester(2026, 3))
    assert api("GET", PATH + "/current", 200, None)["id"] == fall["id"]

    spring = api("POST", PATH, 201, "adv", semester(2027, 1))
    assert api("GET", PATH + "/current", 200, None)["id"] == spring["id"]

    api("POST", PATH, 201, "adv", semester(2027, 2))

    listed = api("GET", PATH, 200, "s1")
    assert [(x["name"], x["is_current"]) for x in listed["items"]] == [
        ("Summer 2027", True),
        ("Spring 2027", False),
        ("Fall 2026", False),
    ] and listed["total"] == 3

    assert len(api("GET", PATH + "?size=2&page=2", 200)["items"]) == 1
    api("GET", PATH + "?size=500", 422)

    for bad in (semester(2026, 4), semester(1999, 1), semester(2028, 1, "2020-01-01"), {}):
        api("POST", PATH, 422, "adv", bad)

    assert (
        api("PATCH", f"{PATH}/{spring['id']}", 200, "adv", {"end_date": "2098-05-05"})["end_date"]
        == "2098-05-05"
    )

    api("PATCH", PATH + "/1", 401, None, {"end_date": "2098-05-05"})
    api("PATCH", PATH + "/1", 403, "s1", {"end_date": "2098-05-05"})
    api("PATCH", PATH + "/99", 404, "adv", {"end_date": "2098-05-05"})
    api("PATCH", PATH + "/1", 422, "adv", {"end_date": "2020-01-01"})
    api("PATCH", PATH + "/1", 422, "adv", {"end_date": None})

    # failed insert must not leave the club without a current semester
    with new_session() as s:
        with patch.object(s, "scalar", return_value=None):
            with pytest.raises(HTTPException) as error:
                semesters.create_semester(s, SemesterCreate(**semester(2026, 3)), s.get(User, 1))
            assert error.value.status_code == 409

    assert api("GET", PATH + "/current", 200, None)["name"] == "Summer 2027"


def test_new_semester_closes_the_old_sessions(api, new_session):
    semester = lambda y, n, d="2099-01-01": {"year": y, "semester_number": n, "end_date": d}

    PATH = "/semesters"

    def add(sem, name, **k):
        with new_session() as s:
            add_session(s, name, semester_id=sem, **k)
            s.commit()

    def states():
        with new_session() as s:
            return {
                x.name: (x.status.value, x.closed_at is not None, x.closed_by)
                for x in s.scalars(select(ClubSession))
            }

    OPEN = ("ACTIVE", False, None)
    AUTO_CLOSED = ("CLOSED", True, None)
    FORCE_CLOSED = ("CLOSED", True, 1)

    fall = api("POST", PATH, 201, "adv", semester(2026, 3))["id"]
    add(fall, "a1")
    add(fall, "a2")
    add(fall, "forced", status=SessionStatus.CLOSED, closed_at=datetime.now(timezone.utc), closed_by=1)

    api("POST", PATH, 409, "adv", semester(2026, 3))
    assert states() == {"a1": OPEN, "a2": OPEN, "forced": FORCE_CLOSED}

    spring = api("POST", PATH, 201, "adv", semester(2027, 1))["id"]
    assert states() == {"a1": AUTO_CLOSED, "a2": AUTO_CLOSED, "forced": FORCE_CLOSED}
    add(spring, "b1")

    set_fall_url = f"{PATH}/{fall}/set-current"

    api("POST", set_fall_url, 401, None)
    api("POST", set_fall_url, 403, "s1")
    api("POST", PATH + "/99/set-current", 404)
    api("POST", f"{PATH}/{spring}/set-current", 409)

    r = api("POST", set_fall_url, 200, "man")
    assert r["is_current"] and r["set_by"]["name"] == "man"

    assert states() == {"a1": OPEN, "a2": OPEN, "forced": FORCE_CLOSED, "b1": AUTO_CLOSED}
    assert api("GET", PATH + "/current", 200, None)["id"] == fall

    api("POST", f"{PATH}/{spring}/set-current", 200)
    assert states() == {"a1": AUTO_CLOSED, "a2": AUTO_CLOSED, "forced": FORCE_CLOSED, "b1": OPEN}

    with new_session() as s:
        s.get(Semester, fall).end_date = date.today()
        s.commit()

    api("POST", set_fall_url, 200)
    assert states() == {"a1": AUTO_CLOSED, "a2": AUTO_CLOSED, "forced": FORCE_CLOSED, "b1": AUTO_CLOSED}

    api("POST", f"{PATH}/{spring}/set-current", 200)

    # a failed insert rolls back the session closing as well
    with new_session() as s:
        with patch.object(s, "scalar", return_value=None):
            with pytest.raises(HTTPException) as error:
                semesters.create_semester(s, SemesterCreate(**semester(2026, 3)), s.get(User, 1))
            assert error.value.status_code == 409

    assert states()["b1"] == OPEN and api("GET", PATH + "/current", 200, None)["id"] == spring
