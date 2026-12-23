from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models import Contest, Notification, Registration, RegistrationForm, Seminar
from app.models.enums import ContestCategory, RegistrationFormItemType, RegistrationStatus
from tests.helpers import in_days


def test_seminars(api, ids, new_session):
    now = datetime.now(timezone.utc)

    PATH = "/seminars"

    def seminar(t="A", d=5, **k):
        return {
            **dict(
                title=t,
                description="d",
                start_time=in_days(d),
                room="1",
                speaker="Dr X",
                registration_form={"fields": [{"label": "Q", "field_type": "TEXT_BOX"}]},
            ),
            **k,
        }

    assert api("GET", PATH, 200, None)["total"] == 0

    api("POST", PATH, 401, None, seminar())
    api("POST", PATH, 403, "exe", seminar())
    api("POST", PATH, 422, "adv", seminar(d=-1))
    api("POST", PATH, 422, "adv", seminar(registration_form=None))

    first = api("POST", PATH, 201, "man", seminar())
    second = api("POST", PATH, 201, "adv", seminar("B", 9))
    assert first["created_by"]["name"] == "man" and first["registration_count"] == 0

    with new_session() as s:
        s.add(
            Seminar(
                title="Old",
                description="d",
                start_time=now - timedelta(days=3),
                room="1",
                speaker="x",
                created_by=1,
            )
        )
        s.add(Contest(category=ContestCategory.INTERNAL, title="C", description="d", created_by=1))
        s.flush()
        f = s.scalar(select(RegistrationForm).where(RegistrationForm.item_id == first["id"]))
        assert f.item_type.value == "SEMINAR" and [z.label for z in f.fields] == ["Q"] and not f.is_published
        for t, w, st in (
            ("SEMINAR", "s1", "REGISTERED"),
            ("SEMINAR", "s2", "CANCELLED"),
            ("CONTEST", "s2", "REGISTERED"),
        ):
            s.add(
                Registration(
                    item_type=RegistrationFormItemType[t],
                    item_id=1,
                    student_id=ids[w],
                    status=RegistrationStatus[st],
                )
            )
        s.commit()

    titles = lambda qs="": [z["title"] for z in api("GET", PATH + qs, 200, None)["items"]]

    assert (
        titles() == ["B", "A", "Old"]
        and titles("?upcoming=true") == ["B", "A"]
        and titles("?upcoming=false") == ["Old"]
        and titles("?size=2&page=2") == ["Old"]
    )
    api("GET", PATH + "?size=0", 422, None)

    first_url = f"{PATH}/{first['id']}"
    second_url = f"{PATH}/{second['id']}"

    z = api("GET", first_url, 200, "s1")
    assert z["registration_count"] == 1 and z["my_registration"]["status"] == "REGISTERED"
    assert api("GET", first_url, 200, "s2")["my_registration"]["status"] == "CANCELLED"
    assert api("GET", first_url, 200, None)["my_registration"] is None
    api("GET", PATH + "/99", 404, None)

    api("PATCH", first_url, 401, None, {"room": "2"})
    api("PATCH", first_url, 403, "exe", {"room": "2"})
    api("PATCH", PATH + "/99", 404, "adv", {"room": "2"})

    api(
        "POST",
        "/scopes",
        201,
        "adv",
        dict(user_id=ids["exe"], role="EXECUTIVE", target_type="SEMINAR", target_id=first["id"]),
    )

    assert api("PATCH", first_url, 200, "exe", {"room": "2"})["room"] == "2"
    api("PATCH", second_url, 403, "exe", {"room": "2"})
    api("PATCH", first_url, 403, "tr", {"room": "2"})

    for bad in ({"start_time": in_days(-1)}, {"title": None}, {"start_time": "2099-01-01T00:00:00"}):
        api("PATCH", first_url, 422, "adv", bad)

    api("PATCH", first_url, 200, "adv", {})
    api("PATCH", first_url, 200, "adv", {"cover_photo": None})

    with new_session() as s:
        assert [(n.recipient_id, n.message, n.item_type.value) for n in s.scalars(select(Notification))] == [
            (ids["s1"], "A was updated", "SEMINAR")
        ] * 2

    api("POST", first_url + "/publish", 401, None)
    api("POST", first_url + "/publish", 403, "s1")
    api("POST", second_url + "/publish", 403, "exe")
    api("POST", first_url + "/publish", 200, "exe")
    api("POST", first_url + "/publish", 409, "adv")
    api("POST", PATH + "/99/publish", 404, "adv")

    with new_session() as s:
        assert [
            f.is_published for f in s.scalars(select(RegistrationForm).order_by(RegistrationForm.id))
        ] == [True, False]
