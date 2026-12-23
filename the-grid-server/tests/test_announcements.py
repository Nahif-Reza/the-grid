import smtplib

from sqlalchemy import func, select

from app.config import settings
from app.models import Announcement, Contest, Mention, Notification, Registration, SessionEnrollment
from app.models.enums import (
    ContestCategory,
    ContestFeeType,
    MentionSourceType,
    RegistrationFormItemType,
    RegistrationPaymentStatus,
    RegistrationStatus,
    SessionEnrollmentStatus,
    SessionType,
)
from app.services import announcements
from app.services.mentions import save_mentions
from tests.helpers import add_semester, add_session


def test_announcements(api, ids, new_session, monkeypatch):
    monkeypatch.setattr(announcements, "SessionLocal", new_session)

    sent = []
    fail = {"login": False, "to": None, "drop": None}

    class FakeGmail:
        def __init__(s, h, p, timeout):
            assert (h, p) == ("smtp.gmail.com", 465)

        def login(s, u, p):
            if fail["login"]:
                raise smtplib.SMTPAuthenticationError(535, b"bad")

        def close(s):
            pass

        def __enter__(s):
            return s

        def __exit__(s, *first):
            pass

        def send_message(s, m):
            if m["To"] == fail["drop"]:
                raise smtplib.SMTPServerDisconnected("gone")
            if m["To"] == fail["to"]:
                raise smtplib.SMTPRecipientsRefused({})
            sent.append(m)

    monkeypatch.setattr(smtplib, "SMTP_SSL", FakeGmail)

    PATH = "/announcements"
    in_app = lambda **k: {**dict(kind="GLOBAL_IN_APP", title="T", description="Hi"), **k}
    global_email = lambda **k: in_app(kind="GLOBAL_EMAIL", **k)
    item_email = lambda t, to_contest, **k: in_app(kind="ITEM_EMAIL", item_type=t, item_id=to_contest, **k)

    with new_session() as s:
        for ti, f in (("Free", ContestFeeType.FREE), ("Paid", ContestFeeType.PAID)):
            s.add(
                Contest(
                    category=ContestCategory.INTERNAL, title=ti, description="d", created_by=1, fee_type=f
                )
            )
            s.flush()
        add_semester(s)
        add_session(s, "S", SessionType.ADVANCED)
        register = lambda c_, w, st="REGISTERED", p=None: s.add(
            Registration(
                item_type=RegistrationFormItemType.CONTEST,
                item_id=c_,
                student_id=ids[w],
                status=RegistrationStatus[st],
                payment_status=p and RegistrationPaymentStatus[p],
            )
        )
        register(1, "s1")
        register(1, "s2", "CANCELLED")
        register(2, "s1", p="PAID")
        register(2, "s2", p="UNPAID")
        for w, st in (("s1", "PENDING"), ("s2", "REJECTED")):
            s.add(SessionEnrollment(session_id=1, student_id=ids[w], status=SessionEnrollmentStatus[st]))
        s.commit()

    # permission
    api("POST", PATH, 401, None, in_app())
    api("POST", PATH, 403, "s1", in_app())
    api("POST", PATH, 403, "exe", in_app())
    api("POST", "/announcement-permissions", 201, "adv", {"user_id": ids["exe"]})

    first = api(
        "POST",
        PATH,
        201,
        "exe",
        in_app(
            title="First",
            description=f"Hey @[Ann B]({ids['s1']}) and @[x]({ids['s1']}) @[no](999) @s2 [link](5)",
        ),
    )
    api("POST", PATH, 403, "exe", global_email())
    api("POST", PATH, 403, "exe", item_email("CONTEST", 1))

    api("POST", PATH, 422, "adv", in_app(item_type="CONTEST", item_id=1))
    api("POST", PATH, 422, "adv", in_app(kind="ITEM_EMAIL"))

    with new_session() as s:
        assert [
            (m.source_type.value, m.source_id, m.mentioned_user_id) for m in s.scalars(select(Mention))
        ] == [("ANNOUNCEMENT", first["id"], ids["s1"])]
        n = s.scalars(select(Notification)).all()
        assert [(x.recipient_id, x.type.value, x.item_type.value, x.item_id, x.message) for x in n] == [
            (ids["s1"], "MENTION", "ANNOUNCEMENT", first["id"], "exe mentioned you in First")
        ]
        save_mentions(
            s, MentionSourceType.ANNOUNCEMENT, first["id"], f"@[a]({ids['s1']}) @[b]({ids['s2']})", "again"
        )
        s.commit()
        assert s.scalar(select(func.count()).select_from(Notification)) == 2

    # email setup errors save nothing
    api("POST", PATH, 503, "adv", global_email())
    monkeypatch.setattr(settings, "gmail_address", "club@gmail.com")
    monkeypatch.setattr(settings, "gmail_app_password", "pw")

    fail["login"] = True
    api("POST", PATH, 502, "adv", global_email())
    fail["login"] = False

    with new_session() as s:
        assert s.scalar(select(func.count()).select_from(Announcement)) == 1

    assert sent == []

    # item emails
    api("POST", PATH, 404, "adv", item_email("CONTEST", 99))
    api("POST", PATH, 404, "adv", item_email("SEMINAR", 1))

    to_contest = api(
        "POST",
        PATH,
        201,
        "adv",
        item_email("CONTEST", 1, title="Line\nbreak", description=f"pw for @[Ann B]({ids['s1']})"),
    )
    assert [(m["To"], m["Subject"], m.get_content().strip()) for m in sent] == [
        ("s1@x.com", "Line break", "pw for @Ann B")
    ], sent

    api("POST", PATH, 201, "adv", item_email("CONTEST", 2))
    assert sent[-1]["To"] == "s1@x.com" and len(sent) == 2
    api("POST", PATH, 201, "adv", item_email("SESSION", 1))
    assert len(sent) == 3

    api(
        "POST",
        "/scopes",
        201,
        "adv",
        dict(user_id=ids["exe"], role="EXECUTIVE", target_type="CONTEST", target_id=1),
    )
    api("POST", PATH, 201, "exe", item_email("CONTEST", 1))
    api("POST", PATH, 403, "exe", item_email("CONTEST", 2))

    with new_session() as s:
        s.scalar(
            select(Registration).where(Registration.item_id == 1, Registration.student_id == ids["s1"])
        ).status = RegistrationStatus.PAUSED
        s.commit()

    api("POST", PATH, 409, "adv", item_email("CONTEST", 1))

    # global email: one refused, then a dropped connection
    sent.clear()
    fail["to"] = "s2@x.com"
    to_everyone = api("POST", PATH, 201, "man", global_email())
    assert len(sent) == len(ids) - 1
    fail["to"] = None

    sent.clear()
    fail["drop"] = "tr@x.com"
    api("POST", PATH, 201, "man", global_email())
    assert len(sent) == 3
    fail["drop"] = None

    # reading
    assert [x["id"] for x in api("GET", PATH, 200, None)["items"]] == [first["id"]]
    api("GET", f"{PATH}/{first['id']}", 200, None)

    for w, k in ((None, 404), ("s1", 404), ("exe", 404), ("adv", 200)):
        api("GET", f"{PATH}/{to_everyone['id']}", k, w)

    for w, k in ((None, 404), ("s1", 404), ("exe", 200), ("man", 200)):
        api("GET", f"{PATH}/{to_contest['id']}", k, w)

    api("GET", PATH + "/99", 404, "adv")

    api("GET", "/emails", 401, None)
    api("GET", "/emails", 403, "exe")
    z = api("GET", "/emails?size=100", 200)
    assert (
        z["total"] == 4 + len(ids) - 1 + 3
        and "body" not in z["items"][0]
        and z["items"][-1]["sent_by"]["name"] == "adv"
    )

    z = api("GET", "/emails?item_type=CONTEST&item_id=1", 200)
    assert z["total"] == 2
    assert api("GET", f"/emails/{z['items'][-1]['id']}", 200)["body"] == "pw for @Ann B"
    api("GET", "/emails/1", 403, "exe")
    api("GET", "/emails/999", 404)
