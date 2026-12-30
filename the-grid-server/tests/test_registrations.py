from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.models import (
    Contest,
    FormField,
    Notification,
    Payment,
    Registration,
    Seminar,
    StudentProfile,
    UserRole,
)
from app.models.enums import (
    NotificationType,
    PaymentMethod,
    PaymentStatus,
    RegistrationPaymentStatus,
    RegistrationStatus,
    Role,
)
from tests.helpers import PAID, add_semester, add_session, external_contest, in_days, internal_contest


def test_registrations(api, ids, new_session):
    now = datetime.now(timezone.utc)

    with new_session() as s:
        add_semester(s)
        add_session(s, "A")
        # tr is also a Student, like a real internal Trainer
        s.add(UserRole(user_id=ids["tr"], role=Role.STUDENT))
        s.add(StudentProfile(user_id=ids["tr"], student_id="221tr", codeforces_handle="t"))
        s.commit()

    api(
        "POST",
        "/scopes",
        201,
        "adv",
        dict(user_id=ids["tr"], role="TRAINER", target_type="SESSION", target_id=1),
    )
    api("POST", "/sessions/1/enroll", 201, "s1")

    free = api("POST", "/contests", 201, "adv", internal_contest("Free"))
    paid_contest = api("POST", "/contests", 201, "adv", internal_contest("Paid", **PAID))
    session_contest = api(
        "POST",
        "/contests",
        201,
        "tr",
        internal_contest("Sess", internal_type="SESSION_SPECIFIC", session_id=1),
    )
    external = api("POST", "/contests", 201, "adv", external_contest())

    seminar = api(
        "POST",
        "/seminars",
        201,
        "adv",
        dict(
            title="Sem",
            description="d",
            start_time=in_days(3),
            room="1",
            speaker="x",
            registration_form={"fields": []},
        ),
    )

    free_url, paid_url, session_url, external_url = (
        f"/contests/{z['id']}" for z in (free, paid_contest, session_contest, external)
    )
    seminar_url = f"/seminars/{seminar['id']}"

    # forms
    api("GET", free_url + "/form", 404, None)
    assert [z["label"] for z in api("GET", free_url + "/form", 200, "adv")["fields"]] == ["Size", "Note"]
    api("GET", external_url + "/form", 404, "adv")
    api("GET", "/sessions/1/form", 422, "adv")
    api("GET", "/seminars/99/form", 404, None)
    assert api("GET", seminar_url + "/form", 200, None)["fields"] == []

    new_form = {
        "fields": [
            {"label": "Size", "field_type": "SELECTION", "options": ["S", "M"], "is_required": True},
            {"label": "Agree", "field_type": "CHECKBOX", "is_required": True},
            {"label": "Note", "field_type": "TEXT_BOX"},
        ]
    }

    api("PUT", free_url + "/form", 401, None, new_form)
    api("PUT", free_url + "/form", 404, "s1", new_form)
    api("PUT", seminar_url + "/form", 403, "s1", new_form)
    api("PUT", free_url + "/form", 422, "adv", {"fields": [{"label": "a", "field_type": "SELECTION"}]})

    z = api("PUT", free_url + "/form", 200, "man", new_form)
    assert [(f["label"], f["position"]) for f in z["fields"]] == [("Size", 0), ("Agree", 1), ("Note", 2)]
    field_ids = [f["id"] for f in z["fields"]]

    assert api("PUT", session_url + "/form", 200, "tr", {"fields": []})["fields"] == []
    api("PUT", paid_url + "/form", 200, "adv", {"fields": []})

    with new_session() as s:
        assert s.scalar(select(func.count()).select_from(FormField)) == 3

    REGISTRATIONS = "/registrations"
    no_answers = {"answers": []}

    api("POST", seminar_url + REGISTRATIONS, 409, "s1", no_answers)
    api("POST", free_url + REGISTRATIONS, 404, "s1", no_answers)

    for u in (free_url, paid_url, session_url, seminar_url):
        api("POST", u + "/publish", 200, "adv")

    api("PUT", free_url + "/form", 409, "adv", new_form)
    api("GET", free_url + "/form", 200, None)

    valid = {
        "answers": [
            {"field_id": field_ids[0], "value": "S"},
            {"field_id": field_ids[1], "value": "true"},
            {"field_id": field_ids[2], "value": " hi "},
        ]
    }

    api("POST", free_url + REGISTRATIONS, 401, None, valid)
    api("POST", free_url + REGISTRATIONS, 403, "exe", valid)
    api("POST", free_url + REGISTRATIONS, 403, "ban", valid)
    api("POST", external_url + REGISTRATIONS, 404, "s1", no_answers)

    assert "handle" in api("POST", free_url + REGISTRATIONS, 409, "s1", valid)["detail"]

    with new_session() as s:
        for w in ("s1", "s2"):
            s.scalar(select(StudentProfile).where(StudentProfile.user_id == ids[w])).codeforces_handle = (
                "h" + w
            )
        s.commit()

    answers = lambda *v: {"answers": [{"field_id": f, "value": x} for f, x in v]}

    for bad in (
        no_answers,
        answers((field_ids[0], "XL"), (field_ids[1], "true")),
        answers((field_ids[0], "S"), (field_ids[1], "yes")),
        answers((field_ids[0], "S"), (field_ids[1], "false")),
        answers((field_ids[0], "S"), (field_ids[1], "true"), (999, "x")),
        answers((field_ids[0], ""), (field_ids[1], "true")),
        answers((field_ids[0], "S"), (field_ids[0], "M")),
    ):
        api("POST", free_url + REGISTRATIONS, 422, "s1", bad)

    first = api("POST", free_url + REGISTRATIONS, 201, "s1", valid)
    assert first["status"] == "REGISTERED" and first["payment_status"] is None
    api("POST", free_url + REGISTRATIONS, 409, "s1", valid)
    second = api(
        "POST", free_url + REGISTRATIONS, 201, "s2", answers((field_ids[0], "M"), (field_ids[1], "true"))
    )

    paid_registration = api("POST", paid_url + REGISTRATIONS, 201, "s1", no_answers)
    assert paid_registration["payment_status"] == "UNPAID"

    api("POST", session_url + REGISTRATIONS, 404, "s2", no_answers)
    api("POST", session_url + REGISTRATIONS, 403, "tr", no_answers)
    api("POST", session_url + REGISTRATIONS, 201, "s1", no_answers)
    seminar_registration = api("POST", seminar_url + REGISTRATIONS, 201, "s2", no_answers)

    def notes(w):
        with new_session() as s:
            return [
                x.message
                for x in s.scalars(
                    select(Notification)
                    .where(
                        Notification.recipient_id == ids[w],
                        Notification.type == NotificationType.REGISTRATION_CONFIRMED,
                    )
                    .order_by(Notification.id)
                )
            ]

    assert notes("s1") == ["You are registered for Free", "You are registered for Sess"] and notes("s2") == [
        "You are registered for Free",
        "You are registered for Sem",
    ]

    # list
    api("GET", free_url + REGISTRATIONS, 401, None)
    api("GET", free_url + REGISTRATIONS, 403, "s1")
    api("GET", session_url + REGISTRATIONS, 403, "tr")
    api("GET", free_url + REGISTRATIONS, 403, "exe")

    api(
        "POST",
        "/scopes",
        201,
        "adv",
        dict(user_id=ids["exe"], role="EXECUTIVE", target_type="CONTEST", target_id=free["id"]),
    )

    z = api("GET", free_url + REGISTRATIONS, 200, "exe")
    assert (
        z["total"] == 2
        and z["items"][0]["student_id"] == "221s1"
        and [(a["label"], a["field_type"], a["value"]) for a in z["items"][0]["answers"]]
        == [("Size", "SELECTION", "S"), ("Agree", "CHECKBOX", "true"), ("Note", "TEXT_BOX", "hi")]
        and z["items"][0]["payments"] == []
    )

    assert [
        i["student_id"] for i in api("GET", free_url + REGISTRATIONS + "?student_id=221s2", 200)["items"]
    ] == ["221s2"]
    assert api("GET", free_url + REGISTRATIONS + "?student_id=%25", 200)["total"] == 0
    assert api("GET", paid_url + REGISTRATIONS + "?payment_status=PAID", 200)["total"] == 0
    api("GET", paid_url + REGISTRATIONS, 403, "exe")

    assert api("GET", "/me/registrations", 200, "s1")["total"] == 3
    assert api("GET", "/me/registrations?item_type=SEMINAR", 200, "s2")["total"] == 1
    api("GET", "/me/registrations", 403, "exe")

    # cancel and register again
    cancel_url = lambda i: f"/registrations/{i}/cancel"

    api("POST", cancel_url(first["id"]), 401, None)
    api("POST", cancel_url(first["id"]), 403, "s2")
    api("POST", cancel_url(999), 404, "s1")
    z = api("POST", cancel_url(first["id"]), 200, "s1")
    assert z["status"] == "CANCELLED" and z["cancelled_at"]
    api("POST", cancel_url(first["id"]), 409, "s1")

    assert api("GET", free_url, 200, "s1")["registration_count"] == 1
    assert api("GET", free_url + REGISTRATIONS + "?status=CANCELLED", 200)["total"] == 1

    z = api("POST", free_url + REGISTRATIONS, 201, "s1", answers((field_ids[0], "M"), (field_ids[1], "true")))
    assert z["id"] == first["id"] and z["cancelled_at"] is None

    assert [
        a["value"]
        for i in api("GET", free_url + REGISTRATIONS + "?student_id=221s1", 200)["items"]
        for a in i["answers"]
    ] == ["M", "true"]

    def change(f):
        with new_session() as s:
            f(s)
            s.commit()

    change(
        lambda s: setattr(
            s.get(Registration, paid_registration["id"]), "payment_status", RegistrationPaymentStatus.PAID
        )
    )
    api("POST", cancel_url(paid_registration["id"]), 409, "s1")

    change(
        lambda s: s.add(
            Payment(
                registration_id=paid_registration["id"],
                amount=5,
                method=PaymentMethod.OFFLINE,
                status=PaymentStatus.SUCCESS,
                marked_by=1,
            )
        )
    )
    assert api("GET", paid_url + REGISTRATIONS, 200)["items"][0]["payments"][0]["marked_by"]["name"] == "adv"

    change(lambda s: setattr(s.get(Registration, second["id"]), "status", RegistrationStatus.PAUSED))
    api("POST", cancel_url(second["id"]), 409, "s2")
    api("POST", free_url + REGISTRATIONS, 409, "s2", valid)

    change(lambda s: setattr(s.get(Contest, free["id"]), "registration_deadline", now - timedelta(hours=1)))
    api("POST", cancel_url(first["id"]), 200, "s1")
    api("POST", free_url + REGISTRATIONS, 409, "s1", valid)

    change(lambda s: setattr(s.get(Seminar, seminar["id"]), "start_time", now - timedelta(hours=1)))
    api("POST", cancel_url(seminar_registration["id"]), 409, "s2")
    api("POST", seminar_url + REGISTRATIONS, 409, "s1", no_answers)
