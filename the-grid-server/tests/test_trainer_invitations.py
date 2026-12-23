from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models import TrainerInvitation, UserRole
from app.models.enums import Role, TrainerInvitationStatus


def test_trainer_invitations(api, ids, new_session):
    PATH = "/trainer-invitations"
    invite = lambda n: api("POST", PATH, 201, "adv", {"trainer_type": "INTERNAL", "user_id": ids[n]})["id"]

    respond = lambda i, want, u, a=True: api("POST", f"{PATH}/{i}/respond", want, u, {"accept": a})

    a, b, expired = invite("s1"), invite("s2"), invite("s3")

    ext = api(
        "POST",
        PATH,
        201,
        "adv",
        {"trainer_type": "EXTERNAL", "email": "e@x.com", "name": "E", "gender": "MALE"},
    )
    eu = ext["invitee"]["id"]

    api("GET", PATH, 401, None)
    api("GET", PATH, 403, "s1")
    assert api("GET", PATH, 200)["total"] == 4

    assert [k["id"] for k in api("GET", PATH + "?status=PENDING&size=2&page=2", 200)["items"]] == [b, a]

    api("GET", PATH + "?status=FOO", 422)

    api("GET", "/me" + PATH, 401, None)
    assert [k["id"] for k in api("GET", "/me" + PATH, 200, "s1")] == [a]
    assert api("GET", "/me" + PATH, 200, "s4") == []

    respond(a, 401, None)
    respond(999, 404, "s1")
    respond(a, 403, "s2")
    respond(a, 403, "adv")
    api("POST", f"{PATH}/{a}/respond", 422, "s1", {})

    r = respond(a, 200, "s1")
    assert r["status"] == "ACCEPTED" and r["responded_at"]

    respond(a, 409, "s1")
    respond(a, 409, "s1", False)

    assert respond(b, 200, "s2", False)["status"] == "DECLINED"
    invite("s2")

    ids["eu"] = eu  # so api() can sign in as them

    respond(ext["id"], 200, "eu")

    with new_session() as s:
        s.get(TrainerInvitation, expired).expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
        s.commit()

    respond(expired, 409, "s3")

    with new_session() as s:
        s.add(
            TrainerInvitation(
                id=50, invitee_user_id=ids["s1"], invited_by=1, status=TrainerInvitationStatus.PENDING
            )
        )
        s.commit()

    respond(50, 409, "s1")

    with new_session() as s:
        roles = {
            (r.user_id, r.trainer_type.value, r.assigned_by)
            for r in s.scalars(
                select(UserRole).where(UserRole.role == Role.TRAINER, UserRole.assigned_by.is_not(None))
            )
        }
        assert roles == {(ids["s1"], "INTERNAL", 1), (eu, "EXTERNAL", 1)}, roles
        assert s.get(TrainerInvitation, 50).status == TrainerInvitationStatus.PENDING
