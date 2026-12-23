"""The same request sent several times at once. SQLite has no row locks, so these need TEST_DATABASE_URL."""
import os
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import func, select

from app.core.security import create_access_token
from app.models import Payment, Registration, Semester, SessionEnrollment
from app.models.enums import RegistrationFormItemType, RegistrationPaymentStatus, RegistrationStatus
from tests.helpers import PAID, add_semester, add_session, internal_contest

pytestmark = pytest.mark.skipif(not os.environ.get("TEST_DATABASE_URL"), reason="needs Postgres")


@pytest.fixture
def send_together(client, ids):
    def send(who: str, url: str, bodies: list[dict | None]) -> list[int]:
        headers = {"Authorization": f"Bearer {create_access_token(ids[who])}"}
        with ThreadPoolExecutor(len(bodies)) as pool:
            responses = pool.map(lambda body: client.post(url, json=body, headers=headers), bodies)
            return sorted(response.status_code for response in responses)

    return send


def test_enrolling_twice_at_once(send_together, new_session):
    with new_session() as s:
        add_semester(s)
        add_session(s, "A")
        s.commit()
    assert send_together("s1", "/sessions/1/enroll", [None] * 5) == [201, 409, 409, 409, 409]
    with new_session() as s:
        assert s.scalar(select(func.count()).select_from(SessionEnrollment)) == 1


def test_marking_a_payment_twice_at_once(send_together, api, ids, new_session):
    contest_id = api("POST", "/contests", 201, "adv", internal_contest(**PAID))["id"]
    with new_session() as s:
        s.add(Registration(
            item_type=RegistrationFormItemType.CONTEST, item_id=contest_id, student_id=ids["s1"],
            status=RegistrationStatus.REGISTERED, payment_status=RegistrationPaymentStatus.UNPAID,
        ))
        s.commit()
    with ThreadPoolExecutor(1) as pool, new_session() as s:
        # Hold the row until all five requests have reached it, so they really do overlap.
        s.get(Registration, 1, with_for_update=True)
        statuses = pool.submit(send_together, "adv", "/registrations/1/payments/offline", [None] * 5)
        time.sleep(1)
        s.rollback()
        assert statuses.result() == [201, 409, 409, 409, 409]
    with new_session() as s:
        assert s.scalar(select(func.count()).select_from(Payment)) == 1


def test_creating_semesters_at_once_leaves_one_current(send_together, new_session):
    bodies = [{"year": 2030 + i, "semester_number": 1, "end_date": "2099-01-01"} for i in range(5)]
    statuses = send_together("adv", "/semesters", bodies)
    assert 201 in statuses and set(statuses) <= {201, 409}
    with new_session() as s:
        assert s.scalar(select(func.count()).select_from(Semester).where(Semester.is_current)) == 1
