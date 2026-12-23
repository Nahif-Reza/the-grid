from datetime import date, timedelta

from sqlalchemy import func, select

from app.config import settings
from app.core.security import create_access_token
from app.models import AdvisorProfile, ClubInfo, Contest, Notification
from app.models.enums import ContestCategory, NotificationType
from tests.helpers import add_semester


def test_history_uploads_and_mentions(api, ids, new_session, client, monkeypatch):
    today = date.today()
    mention = lambda w: f"hi @[x]({ids[w]})"

    z = api("GET", "/history", 200, None)
    assert (
        z["club_info"] is None
        and z["entries"] == []
        and [(m["user"]["name"], m["role"]) for m in z["committee"]]
        == [("adv", "ADVISOR"), ("man", "MANAGER"), ("exe", "EXECUTIVE")]
    )

    with new_session() as s:
        s.add(AdvisorProfile(user_id=ids["adv"], room_number="R1"))
        s.commit()

    m = api("GET", "/history", 200, None)["committee"]
    assert m[0]["room_number"] == "R1" and m[0]["email"] == "adv@x.com" and m[1]["room_number"] is None

    club_info = {"description": "club"}
    api("PUT", "/club-info", 401, None, club_info)
    api("PUT", "/club-info", 403, "exe", club_info)
    api("PUT", "/club-info", 422, "adv", {})
    api("PUT", "/club-info", 200, "adv", club_info)
    assert api("PUT", "/club-info", 200, "man", {"description": mention("s1")})["updated_by"]["name"] == "man"

    with new_session() as s:
        assert s.scalar(select(func.count()).select_from(ClubInfo)) == 1

    add_external = lambda t, d: api(
        "POST",
        "/contests",
        201,
        "adv",
        dict(
            category="EXTERNAL",
            title=t,
            description=mention("s2"),
            host_university="U",
            contest_date=(today + timedelta(days=d)).isoformat(),
            links=[{"label": "a", "url": "https://a.b"}],
        ),
    )["id"]

    old, new = add_external("Old", -3), add_external("New", 3)

    with new_session() as s:
        s.add(Contest(category=ContestCategory.INTERNAL, title="I", description="d", created_by=1))
        s.commit()

    entry = lambda **k: {**dict(entry_type="ICPC", title="H", year=2025, description="d"), **k}
    PATH = "/history-entries"

    api("POST", PATH, 401, None, entry())
    api("POST", PATH, 403, "exe", entry())
    api("POST", PATH, 422, "adv", entry(year=1900))
    api("POST", PATH, 404, "adv", entry(external_contest_id=99))
    api("POST", PATH, 409, "adv", entry(external_contest_id=new))
    api("POST", PATH, 409, "adv", entry(external_contest_id=3))

    assert api("GET", "/contests", 200, None)["total"] == 2

    moved = api("POST", PATH, 201, "adv", entry(external_contest_id=old, images=["b", "a"]))
    assert [contest_id["image"] for contest_id in moved["images"]] == ["b", "a"]
    api("POST", PATH, 409, "adv", entry(external_contest_id=old))

    assert [x["title"] for x in api("GET", "/contests", 200, None)["items"]] == ["New"]
    api("GET", f"/contests/{old}", 200, None)

    api("POST", PATH, 201, "man", entry(title="New", year=2026))
    assert [e_["title"] for e_ in api("GET", "/history", 200, None)["entries"]] == ["New", "H"]

    entry_url = f"{PATH}/{moved['id']}"
    api("PATCH", entry_url, 403, "s1", {})
    api("PATCH", PATH + "/99", 404, "adv", {})
    api("PATCH", entry_url, 422, "adv", {"images": None})
    z = api("PATCH", entry_url, 200, "adv", {"title": "Z"})
    assert z["title"] == "Z" and len(z["images"]) == 2

    assert [
        contest_id["image"] for contest_id in api("PATCH", entry_url, 200, "adv", {"images": ["c"]})["images"]
    ] == ["c"]
    assert api("PATCH", entry_url, 200, "adv", {"images": [], "description": mention("s1")})["images"] == []

    # uploads
    def upload(want, data, name="x.png", who="s1"):
        r = client.post(
            "/uploads",
            files={"file": (name, data)},
            headers={"Authorization": "Bearer " + create_access_token(ids[who])} if who else {},
        )
        assert r.status_code == want, (r.status_code, r.text)
        return r.json()

    png = b"\x89PNG\r\n\x1a\n123"
    upload(401, png, who=None)
    u = upload(201, png, "../../evil.html")["url"]
    assert u.startswith(settings.server_url + "/uploads/") and u.endswith(".png") and "evil" not in u

    r = client.get(u.removeprefix(settings.server_url))
    assert r.content == png and r.headers["content-type"] == "image/png"

    for d, x in (
        (b"%PDF-1.7", ".pdf"),
        (b"RIFF1234WEBP", ".webp"),
        (b"\xff\xd8\xff\xe0", ".jpg"),
        (b"GIF89a", ".gif"),
    ):
        assert upload(201, d)["url"].endswith(x)

    upload(415, b"<html>")
    upload(415, b"<svg xmlns='x'/>", "a.svg")
    upload(415, b"")
    monkeypatch.setattr(settings, "max_upload_mb", 1)
    upload(413, png + b"0" * 1024 * 1024)
    assert (
        client.get("/uploads/../app/config.py").status_code == 404
        and client.get("/uploads/").status_code == 404
    )

    # mentions everywhere
    def mentions(w):
        with new_session() as s:
            return [
                (n.message, n.item_type and n.item_type.value)
                for n in s.scalars(
                    select(Notification)
                    .where(Notification.recipient_id == ids[w], Notification.type == NotificationType.MENTION)
                    .order_by(Notification.id)
                )
            ]

    assert mentions("s1") == [
        ("You were mentioned in the club details", None),
        ("You were mentioned in Z", None),
    ], mentions("s1")
    assert mentions("s2") == [
        ("You were mentioned in Old", "CONTEST"),
        ("You were mentioned in New", "CONTEST"),
    ]

    with new_session() as s:
        add_semester(s)
        s.commit()

    session_id = api(
        "POST",
        "/sessions",
        201,
        "adv",
        dict(
            type="BEGINNER",
            name="Se",
            description=mention("tr"),
            day_of_week="MONDAY",
            time="09:00",
            room="1",
            syllabus="s",
        ),
    )["id"]
    api("PATCH", f"/sessions/{session_id}", 200, "adv", {"description": mention("tr") + mention("tr2")})

    material_id = api(
        "POST",
        f"/sessions/{session_id}/materials",
        201,
        "adv",
        dict(kind="OTHER", title="Ma", content="c", description=mention("tr")),
    )["id"]
    api("PATCH", f"/materials/{material_id}", 200, "adv", {"title": "Mb"})

    api(
        "POST",
        "/seminars",
        201,
        "adv",
        dict(
            title="Sm",
            description=mention("tr"),
            start_time="2099-01-01T00:00:00Z",
            room="1",
            speaker="x",
            registration_form={},
        ),
    )

    fame_id = api(
        "POST",
        "/hall-of-fame",
        201,
        "adv",
        dict(name="F", codeforces_profile="https://a.b", picture="p", description="d"),
    )["id"]
    api("PATCH", f"/hall-of-fame/{fame_id}", 200, "adv", {"description": mention("tr")})

    api(
        "POST",
        "/bans",
        201,
        "adv",
        dict(
            student_id=ids["s1"],
            reason=mention("tr"),
            start_date=today.isoformat(),
            end_date=(today + timedelta(days=3)).isoformat(),
        ),
    )

    contest_id = api(
        "POST",
        "/contests",
        201,
        "adv",
        dict(
            category="INTERNAL",
            title="In",
            description=mention("ext"),
            internal_type="WEEKLY",
            judge="VJUDGE",
            link="https://a.b",
            start_time="2099-01-02T00:00:00Z",
            end_time="2099-01-03T00:00:00Z",
            registration_deadline="2099-01-01T00:00:00Z",
            fee_type="FREE",
            registration_form={},
        ),
    )["id"]

    assert mentions("ext") == []
    api("POST", f"/contests/{contest_id}/publish", 200)
    assert mentions("ext") == [("You were mentioned in In", "CONTEST")]

    assert mentions("tr") == [
        ("You were mentioned in Se", "SESSION"),
        ("You were mentioned in Ma", "SESSION"),
        ("You were mentioned in Sm", "SEMINAR"),
        ("You were mentioned in F's Hall of Fame entry", None),
        ("You were mentioned in a ban report", None),
    ], mentions("tr")
    assert mentions("tr2") == [("You were mentioned in Se", "SESSION")]
