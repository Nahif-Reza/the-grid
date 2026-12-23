from datetime import date, timedelta

from sqlalchemy import func, select, update

from app.models import AuditLog, Registration, UserRole
from app.models.enums import RegistrationFormItemType, RegistrationStatus, Role
from tests.helpers import in_days, internal_contest


def test_audit_log(api, ids, new_session):
    PATH = "/audit-logs"

    def logs(qs="", w="adv"):
        return [
            (x["actor"]["name"], x["action"], x["entity_type"], x["entity_id"], x["details"])
            for x in api("GET", PATH + "?size=100&" + qs, 200, w)["items"]
        ]

    def latest(k=1, **f):
        return logs("&".join(f"{a}={ban_id}" for a, ban_id in f.items()))[:k]

    api("GET", PATH, 401, None)
    api("GET", PATH, 403, "exe")
    assert logs() == []

    api("GET", "/me", 200, "s1")
    assert logs() == []

    contest_id = api("POST", "/contests", 201, "man", internal_contest("C"))["id"]
    assert sorted(x[:4] for x in logs()) == [
        ("man", "CREATE", "contests", contest_id),
        ("man", "CREATE", "registration_forms", 1),
    ]

    api(
        "PATCH", f"/contests/{contest_id}", 200, "adv", {"title": "D", "password": "NEWPW", "judge": "VJUDGE"}
    )
    z = latest()[0]
    assert z == (
        "adv",
        "UPDATE",
        "contests",
        contest_id,
        {
            "title": {"old": "C", "new": "D"},
            "judge": {"old": "CODEFORCES", "new": "VJUDGE"},
            "password": "changed",
        },
    ), z

    n = len(logs())
    api("PATCH", f"/contests/{contest_id}", 200, "adv", {"title": "D"})
    api("PATCH", f"/contests/{contest_id}", 422, "adv", {"title": None})
    assert len(logs()) == n

    api(
        "PUT",
        f"/contests/{contest_id}/form",
        200,
        "adv",
        {"fields": [{"label": "Q", "field_type": "TEXT_BOX"}]},
    )
    z = latest()[0]
    assert z[1:3] == ("UPDATE", "registration_forms") and z[4]["fields"][0]["label"] == "Q"

    api("POST", f"/contests/{contest_id}/publish", 200)
    assert latest()[0][4] == {"is_published": {"old": False, "new": True}}

    seminar_id = api(
        "POST",
        "/seminars",
        201,
        "adv",
        dict(title="S", description="d", start_time=in_days(3), room="1", speaker="x", registration_form={}),
    )["id"]
    api("POST", f"/seminars/{seminar_id}/publish", 200)
    assert latest()[0][:4] == ("adv", "UPDATE", "seminars", seminar_id)

    entry_id = api(
        "POST", "/history-entries", 201, "adv", dict(entry_type="ICPC", title="H", year=2025, description="d")
    )["id"]
    api("PATCH", f"/history-entries/{entry_id}", 200, "adv", {"images": ["a"]})
    assert latest()[0] == ("adv", "UPDATE", "history_entries", entry_id, {"images": ["a"]})

    # a duplicate is rolled back together with its log
    api("POST", "/semesters", 201, "adv", dict(year=2026, semester_number=3, end_date="2099-01-01"))
    api(
        "POST",
        "/scopes",
        201,
        "adv",
        dict(user_id=ids["exe"], role="EXECUTIVE", target_type="CONTEST", target_id=contest_id),
    )
    n = len(logs())
    api(
        "POST",
        "/scopes",
        409,
        "adv",
        dict(user_id=ids["exe"], role="EXECUTIVE", target_type="CONTEST", target_id=contest_id),
    )
    assert len(logs()) == n

    # delete keeps the row
    session_id = api(
        "POST",
        "/sessions",
        201,
        "adv",
        dict(
            type="BEGINNER",
            name="Se",
            description="d",
            day_of_week="MONDAY",
            time="09:00",
            room="1",
            syllabus="s",
        ),
    )["id"]
    material_id = api(
        "POST",
        f"/sessions/{session_id}/materials",
        201,
        "adv",
        dict(kind="OTHER", title="Ma", content="c", description="d"),
    )["id"]
    api("DELETE", f"/materials/{material_id}", 204, "man")
    z = latest(action="DELETE")[0]
    assert (
        z[:4] == ("man", "DELETE", "session_materials", material_id)
        and z[4]["title"] == "Ma"
        and z[4]["kind"] == "OTHER"
    )

    api("PATCH", "/me", 200, "s1", {"name": "New", "codeforces_handle": "cf"})
    assert {x[2]: x[4] for x in latest(2)} == {
        "users": {"name": {"old": "s1", "new": "New"}},
        "student_profiles": {"codeforces_handle": {"old": None, "new": "cf"}},
    }

    api(
        "POST",
        "/bans",
        201,
        "adv",
        dict(
            student_id=ids["s1"],
            reason="r",
            start_date=date.today().isoformat(),
            end_date=(date.today() + timedelta(days=3)).isoformat(),
        ),
    )
    assert latest()[0][:3] == ("adv", "CREATE", "bans")
    assert not [x for x in logs() if x[2] in ("notifications", "mentions", "audit_logs", "form_fields")]

    # filters
    assert {x[0] for x in logs(f"actor_id={ids['man']}")} == {"man"}
    assert all(
        x[2] == "contests" and x[3] == contest_id
        for x in logs(f"entity_type=contests&entity_id={contest_id}")
    )
    t = "2099-01-01T00:00:00Z"
    assert logs("since=" + t) == []
    assert len(logs("until=" + t)) == len(logs())
    api("GET", PATH + "?since=2026-01-02T00:00:00Z&until=2026-01-01T00:00:00Z", 422)
    api("GET", PATH + "?action=X", 422)

    # bulk updates
    api("POST", "/semesters", 201, "man", dict(year=2027, semester_number=1, end_date="2099-06-01"))

    z = logs("entity_type=sessions&action=UPDATE")[0]
    assert (
        z[0] == "man"
        and z[3] == session_id
        and z[4]["status"] == {"old": "ACTIVE", "new": "CLOSED"}
        and z[4]["closed_at"]["old"] is None
    ), z

    z = logs("entity_type=semesters&action=UPDATE")
    assert len(z) == 1 and z[0][4] == {"is_current": {"old": True, "new": False}}, z

    with new_session() as s:
        s.add(
            Registration(
                item_type=RegistrationFormItemType.CONTEST,
                item_id=contest_id,
                student_id=ids["s2"],
                status=RegistrationStatus.REGISTERED,
            )
        )
        s.commit()

    api(
        "POST",
        "/bans",
        201,
        "adv",
        dict(
            student_id=ids["s2"],
            reason="r",
            start_date=date.today().isoformat(),
            end_date=(date.today() + timedelta(days=3)).isoformat(),
        ),
    )["id"]

    z = logs("entity_type=registrations")
    assert (
        len(z) == 1 and z[0][0] == "adv" and z[0][4] == {"status": {"old": "REGISTERED", "new": "PAUSED"}}
    ), z

    with new_session() as s:
        n = s.scalar(select(func.count()).select_from(AuditLog))
        s.info["actor_id"] = 1
        s.execute(update(Registration).values(status=RegistrationStatus.REGISTERED))
        s.execute(update(Registration).where(Registration.id == 999).values(status=RegistrationStatus.PAUSED))
        s.rollback()
        assert s.scalar(select(func.count()).select_from(AuditLog)) == n

    with new_session() as s:
        role_id = s.scalar(
            select(UserRole.id).where(UserRole.user_id == ids["exe"], UserRole.role == Role.EXECUTIVE)
        )

    api("POST", f"/user-roles/{role_id}/remove", 200)
    z = logs("entity_type=scopes&action=UPDATE")[0]
    assert z[0] == "adv" and list(z[4]) == ["removed_at"], z
