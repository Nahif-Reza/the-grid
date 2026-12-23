def test_hall_of_fame(api, ids):
    PATH = "/hall-of-fame"
    entry = dict(
        name=" Ann ",
        codeforces_profile="https://codeforces.com/profile/ann",
        picture="/p.png",
        description="ICPC",
    )

    assert api("GET", PATH, 200, None) == []

    api("POST", PATH, 401, None, entry)
    api("POST", PATH, 403, "exe", entry)
    api("POST", PATH, 422, "adv", {**entry, "codeforces_profile": "ann"})
    api("POST", PATH, 422, "adv", {**entry, "description": " "})
    api("POST", PATH, 404, "adv", {**entry, "user_id": 99})

    ann = api("POST", PATH, 201, "man", entry)
    assert ann["name"] == "Ann" and ann["user_id"] is None and ann["added_by"]["name"] == "man"

    bob = api("POST", PATH, 201, "adv", {**entry, "name": "Bob", "user_id": ids["s1"]})
    assert bob["user_id"] == ids["s1"]

    assert [x["name"] for x in api("GET", PATH, 200, None)] == ["Bob", "Ann"]

    bob_url = f"{PATH}/{bob['id']}"

    api("PATCH", bob_url, 401, None, {"name": "X"})
    api("PATCH", bob_url, 403, "s1", {"name": "X"})
    api("PATCH", PATH + "/99", 404, "adv", {"name": "X"})
    api("PATCH", bob_url, 422, "adv", {"name": None})
    api("PATCH", bob_url, 404, "adv", {"user_id": 99})

    z = api("PATCH", bob_url, 200, "adv", {"name": "X"})
    assert z["name"] == "X" and z["user_id"] == ids["s1"]
    assert api("PATCH", bob_url, 200, "man", {"user_id": None})["user_id"] is None
    assert api("PATCH", bob_url, 200, "man", {})["name"] == "X"
