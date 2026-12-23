from datetime import datetime, timedelta, timezone

from app.models import Contest, Scope, Seminar
from app.models.enums import ContestCategory
from tests.helpers import add_semester, add_session


def test_scopes(api, ids, new_session):
    now = datetime.now(timezone.utc)

    with new_session() as s:
        add_semester(s)
        add_session(s, "S")
        s.add(Contest(category=ContestCategory.EXTERNAL, title="C", description="d", created_by=1))
        s.add(Seminar(title="m", description="d", start_time=now, room="1", speaker="x", created_by=1))
        s.commit()

    def grant(want, user, role, t, tid=1, i="adv", **k):
        return api(
            "POST",
            "/scopes",
            want,
            i,
            dict(user_id=ids.get(user, 99), role=role, target_type=t, target_id=tid, **k),
        )

    grant(401, "exe", "EXECUTIVE", "CONTEST", i=None)
    grant(403, "exe", "EXECUTIVE", "CONTEST", i="exe")

    first = grant(201, "exe", "EXECUTIVE", "CONTEST", i="man")
    assert first["granted_by"]["name"] == "man"

    grant(409, "exe", "EXECUTIVE", "CONTEST")
    grant(201, "exe", "EXECUTIVE", "SEMINAR")
    grant(201, "exe", "EXECUTIVE", "SESSION")
    grant(201, "tr", "TRAINER", "SESSION")

    grant(422, "tr", "TRAINER", "CONTEST")
    grant(409, "s1", "TRAINER", "SESSION")
    grant(409, "tr", "EXECUTIVE", "SESSION")
    grant(404, "nobody", "EXECUTIVE", "CONTEST")
    grant(404, "exe", "EXECUTIVE", "CONTEST", 99)
    grant(404, "tr", "TRAINER", "SESSION", 99)

    grant(422, "exe", "EXECUTIVE", "CONTEST", expires_at="2020-01-01T00:00:00Z")

    api("GET", "/scopes", 401, None)
    api("GET", "/scopes", 403, "tr")
    assert api("GET", "/scopes", 200)["total"] == 4

    assert api("GET", f"/scopes?user_id={ids['exe']}&target_type=CONTEST&target_id=1", 200)["total"] == 1
    assert api("GET", "/scopes?size=3&page=2", 200)["items"].__len__() == 1

    remove_url = f"/scopes/{first['id']}/remove"
    api("POST", remove_url, 403, "exe")
    assert api("POST", remove_url, 200)["removed_at"]
    api("POST", remove_url, 409)
    api("POST", "/scopes/99/remove", 404)

    assert api("GET", "/scopes", 200)["total"] == 3
    assert api("GET", "/scopes?active_only=false", 200)["total"] == 4

    expiring = grant(201, "exe", "EXECUTIVE", "CONTEST", expires_at=(now + timedelta(days=1)).isoformat())

    with new_session() as s:
        s.get(Scope, expiring["id"]).expires_at = now - timedelta(hours=1)
        s.commit()

    assert api("GET", "/scopes?target_type=CONTEST", 200)["total"] == 0

    grant(201, "exe", "EXECUTIVE", "CONTEST")

    with new_session() as s:
        assert s.get(Scope, expiring["id"]).removed_at


def test_announcement_permissions(api, ids):
    PATH = "/announcement-permissions"

    api("POST", PATH, 401, None, {"user_id": ids["exe"]})
    api("POST", PATH, 403, "exe", {"user_id": ids["exe"]})
    api("POST", PATH, 409, "adv", {"user_id": ids["s1"]})
    api("POST", PATH, 404, "adv", {"user_id": 99})

    permission = api("POST", PATH, 201, "adv", {"user_id": ids["exe"]})
    api("POST", PATH, 409, "adv", {"user_id": ids["exe"]})
    api("GET", PATH, 403, "exe")
    assert len(api("GET", PATH, 200)) == 1

    assert api("GET", "/me", 200, "exe")["has_announcement_permission"]

    revoke_url = f"{PATH}/{permission['id']}/revoke"
    api("POST", revoke_url, 403, "exe")
    assert api("POST", revoke_url, 200)["revoked_at"]
    api("POST", revoke_url, 409)
    api("POST", PATH + "/99/revoke", 404)

    assert api("GET", PATH, 200) == []
    api("POST", PATH, 201, "adv", {"user_id": ids["exe"]})
