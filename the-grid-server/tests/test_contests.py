from sqlalchemy import func, select

from app.models import ContestStanding, Notification, Registration, RegistrationForm, StudentProfile
from app.models.enums import RegistrationFormItemType, RegistrationPaymentStatus, RegistrationStatus
from tests.helpers import PAID, add_semester, add_session, external_contest, in_days, internal_contest


def test_contests(api, ids, new_session, client):
    PATH = "/contests"

    with new_session() as s:
        add_semester(s)
        for nm in ("A", "B"):
            add_session(s, nm)
        s.commit()

    api(
        "POST",
        "/scopes",
        201,
        "adv",
        dict(user_id=ids["tr"], role="TRAINER", target_type="SESSION", target_id=1),
    )
    api("POST", "/sessions/1/enroll", 201, "s1")

    SESSION_SPECIFIC = dict(internal_type="SESSION_SPECIFIC", session_id=1)

    api("POST", PATH, 401, None, internal_contest())
    api("POST", PATH, 403, "s1", internal_contest())
    api("POST", PATH, 403, "exe", internal_contest())
    api("POST", PATH, 403, "tr", internal_contest())
    api("POST", PATH, 403, "tr", external_contest())
    api("POST", PATH, 403, "tr2", internal_contest(**SESSION_SPECIFIC))
    api("POST", PATH, 403, "tr", internal_contest(internal_type="SESSION_SPECIFIC", session_id=2))

    api("POST", PATH, 404, "adv", internal_contest(internal_type="SESSION_SPECIFIC", session_id=99))
    api("POST", PATH, 422, "adv", internal_contest(session_id=1))
    api("POST", PATH, 422, "adv", internal_contest(end_time=in_days(1)))
    api("POST", PATH, 422, "adv", internal_contest(fee_type="PAID"))

    public = api("POST", PATH, 201, "man", internal_contest("Pub"))
    assert public["password"] == "SECRET" and public["is_published"] is False

    for_session = api("POST", PATH, 201, "tr", internal_contest("Sess", 7, **SESSION_SPECIFIC))
    external = api("POST", PATH, 201, "adv", external_contest())
    assert external["is_published"] is None and external["links"][0]["label"] == "Site"

    paid_contest = api("POST", PATH, 201, "adv", internal_contest("Paid", 9, **PAID))
    api("POST", PATH, 201, "adv", external_contest("Old", -10))

    with new_session() as s:
        form = s.scalar(select(RegistrationForm).where(RegistrationForm.item_id == public["id"]))
        assert [(z.label, z.position, z.options) for z in form.fields] == [
            ("Size", 0, ["S", "M"]),
            ("Note", 1, None),
        ] and not form.is_published
        assert s.scalar(select(func.count()).select_from(RegistrationForm)) == 3

    titles = lambda who, qs="": [z["title"] for z in api("GET", PATH + qs, 200, who)["items"]]

    assert titles(None) == ["X", "Old"]
    assert titles("adv") == ["X", "Paid", "Sess", "Pub", "Old"], titles("adv")
    assert titles("tr") == ["X", "Sess", "Old"]
    assert titles("s1") == ["X", "Old"]

    public_url, session_url, paid_url, external_url = (
        f"{PATH}/{z['id']}" for z in (public, for_session, paid_contest, external)
    )

    api("GET", public_url, 404, None)
    api("GET", public_url, 404, "s1")
    api("GET", public_url, 404, "exe")
    api("GET", public_url, 200, "man")
    api("GET", PATH + "/99", 404, None)

    api(
        "POST",
        "/scopes",
        201,
        "adv",
        dict(user_id=ids["exe"], role="EXECUTIVE", target_type="CONTEST", target_id=public["id"]),
    )

    assert api("GET", public_url, 200, "exe")["password"] == "SECRET"

    api("POST", public_url + "/publish", 401, None)
    api("POST", public_url + "/publish", 404, "s1")
    assert api("POST", public_url + "/publish", 200, "exe")["is_published"]
    api("POST", public_url + "/publish", 409, "adv")
    api("POST", external_url + "/publish", 409, "adv")
    api("POST", session_url + "/publish", 403, "tr")
    api("POST", session_url + "/publish", 200, "man")
    api("POST", paid_url + "/publish", 200, "man")

    with new_session() as s:
        assert all(z.is_published for z in s.scalars(select(RegistrationForm)))

    # password only for staff
    for w in (None, "s1", "tr"):
        assert "password" not in api("GET", public_url, 200, w), w

    for w in ("adv", "man", "exe"):
        assert api("GET", public_url, 200, w)["password"] == "SECRET"

    assert (
        "password" not in api("GET", session_url, 200, "s1")
        and api("GET", session_url, 200, "tr")["password"] == "SECRET"
        and "password" not in api("GET", session_url, 200, "ext")
    )

    api("GET", session_url, 404, None)
    api("GET", session_url, 404, "s2")
    api("GET", session_url, 404, "tr2")
    api("GET", session_url + "/standings", 404, "s2")

    r = client.get(public_url, headers={"Authorization": "Bearer bad"})
    assert r.status_code == 401

    assert titles(None) == ["X", "Paid", "Pub", "Old"]
    assert titles("s1") == ["X", "Paid", "Sess", "Pub", "Old"]
    assert titles("ext") == titles("s1")
    assert titles("s2") == titles(None)

    assert titles(None, "?upcoming=true") == ["X", "Paid", "Pub"]
    assert titles(None, "?upcoming=false") == ["Old"]
    assert titles(None, "?category=EXTERNAL&size=1&page=2") == ["Old"]
    assert titles("s1", "?internal_type=SESSION_SPECIFIC") == ["Sess"]
    api("GET", PATH + "?category=Z", 422, None)

    # registrations
    with new_session() as s:
        for i, (cid, w, ps, st) in enumerate(
            (
                (public["id"], "s1", None, "REGISTERED"),
                (public["id"], "s2", None, "CANCELLED"),
                (paid_contest["id"], "s1", "PAID", "REGISTERED"),
                (paid_contest["id"], "s2", "UNPAID", "REGISTERED"),
            )
        ):
            s.add(
                Registration(
                    item_type=RegistrationFormItemType.CONTEST,
                    item_id=cid,
                    student_id=ids[w],
                    status=RegistrationStatus[st],
                    payment_status=ps and RegistrationPaymentStatus[ps],
                )
            )
        s.scalar(select(StudentProfile).where(StudentProfile.user_id == ids["s1"])).codeforces_handle = "cf1"
        for w, k in (("s1", 2), ("s2", 1)):
            for z in (public, paid_contest):
                s.add(
                    ContestStanding(
                        contest_id=z["id"], student_id=ids[w], rank=k, problems_solved=3, penalty=10
                    )
                )
        s.commit()

    z = api("GET", public_url, 200, "s1")
    assert z["registration_count"] == 1 and z["my_registration"]["status"] == "REGISTERED"
    z = api("GET", public_url, 200, None)
    assert z["my_registration"] is None and z["registration_count"] == 1

    assert [
        (k["rank"], k["handle"], k["student"]["name"])
        for k in api("GET", public_url + "/standings", 200, None)
    ] == [(1, None, "s2"), (2, "cf1", "s1")]

    assert [k["student"]["name"] for k in api("GET", paid_url + "/standings", 200, None)] == ["s1"]
    assert api("GET", external_url + "/standings", 200, None) == []

    # update
    api("PATCH", public_url, 401, None, {"title": "N"})
    api("PATCH", public_url, 403, "s1", {"title": "N"})
    api("PATCH", session_url, 403, "tr", {"title": "N"})
    api("PATCH", paid_url, 403, "exe", {"title": "N"})

    assert api("PATCH", public_url, 200, "exe", {"title": "N"})["title"] == "N"

    for bad in (
        {"judge": "BAD", "title": "t"},
        {"host_university": "U"},
        {"fee_type": "PAID"},
        {"title": None},
        {"end_time": in_days(1)},
        {"start_time": in_days(1)},
        {"amount": "5"},
        {"registration_deadline": in_days(6)},
    ):
        api("PATCH", public_url, 422, "adv", bad)

    api("PATCH", public_url, 200, "adv", {"start_time": in_days(8), "end_time": in_days(9), "password": None})
    api("PATCH", public_url, 200, "adv", {})
    api("PATCH", paid_url, 422, "adv", {"amount": None})
    assert api("PATCH", paid_url, 200, "adv", {"amount": "250"})["amount"] == "250.00"

    assert api(
        "PATCH",
        external_url,
        200,
        "adv",
        {"standings_link": "https://a.b/", "links": [{"label": "L", "url": "https://z.z"}]},
    )["links"] == [{"label": "L", "url": "https://z.z/"}]
    api("PATCH", external_url, 422, "adv", {"judge": "VJUDGE"})
    api("PATCH", external_url, 200, "adv", {"title": "X2"})

    deadline_url = paid_url + "/payment-deadline"

    api("POST", deadline_url, 403, "exe", {"payment_deadline": in_days(5)})
    api("POST", deadline_url, 422, "adv", {"payment_deadline": in_days(2)})
    api("POST", deadline_url, 200, "adv", {"payment_deadline": in_days(5)})
    api("POST", public_url + "/payment-deadline", 409, "adv", {"payment_deadline": in_days(5)})
    api("POST", deadline_url, 422, "adv", {"payment_deadline": in_days(-5)})

    with new_session() as s:
        m = lambda w: [
            z.message
            for z in s.scalars(
                select(Notification).where(Notification.recipient_id == ids[w]).order_by(Notification.id)
            )
        ]
        assert m("s1") == [
            "N was updated",
            "N was updated",
            "Paid was updated",
            "The payment deadline of Paid was extended",
        ], m("s1")
        assert m("s2") == m("s1")[2:]
