from app.models import Notification
from app.models.enums import NotificationKind, NotificationType


def test_notifications(api, ids, new_session):
    PATH = "/me/notifications"

    with new_session() as s:
        for w, k in (("s1", 3), ("s2", 2)):
            for i in range(k):
                s.add(
                    Notification(
                        recipient_id=ids[w],
                        kind=NotificationKind.PERSONAL,
                        type=NotificationType.BAN,
                        message=f"{w}{i}",
                    )
                )
                s.flush()
        s.commit()

    unread = lambda w: api("GET", PATH + "/unread-count", 200, w)["count"]

    api("GET", PATH, 401, None)
    api("GET", PATH + "/unread-count", 401, None)
    api("POST", PATH + "/read", 401, None, {"ids": [1]})
    api("POST", PATH + "/read-all", 401, None)

    z = api("GET", PATH, 200, "s1")
    assert (
        [x["message"] for x in z["items"]] == ["s12", "s11", "s10"]
        and z["items"][0]["read_state"] == "UNREAD"
        and z["items"][0]["type"] == "BAN"
    )
    assert unread("s1") == 3 and unread("s2") == 2 and unread("adv") == 0

    i = [x["id"] for x in z["items"]]
    other_id = api("GET", PATH, 200, "s2")["items"][0]["id"]

    api("POST", PATH + "/read", 200, "s1", {"ids": [i[0], other_id, 999]})
    assert unread("s1") == 2 and unread("s2") == 2
    api("POST", PATH + "/read", 200, "s1", {"ids": [i[0]]})
    assert unread("s1") == 2

    assert [x["message"] for x in api("GET", PATH + "?unread_only=true", 200, "s1")["items"]] == [
        "s11",
        "s10",
    ]
    assert api("GET", PATH + "?size=1&page=3", 200, "s1")["items"][0]["message"] == "s10"
    assert api("GET", PATH, 200, "s1")["total"] == 3

    api("POST", PATH + "/read", 422, "s1", {"ids": []})
    api("POST", PATH + "/read", 422, "s1", {"ids": list(range(101))})
    api("GET", PATH + "?unread_only=x", 422, "s1")

    api("POST", PATH + "/read-all", 200, "s1")
    assert unread("s1") == 0 and unread("s2") == 2
    assert api("GET", PATH + "?unread_only=true", 200, "s1")["total"] == 0
