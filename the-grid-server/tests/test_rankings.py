from sqlalchemy import event, select

from app.models import MonthlyRanking, RankingEntry, StudentProfile
from app.models.enums import RankingCategory, RankingSubcategory


def test_rankings(api, ids, new_session, engine):
    PATH = "/rankings"

    assert api("GET", PATH, 200, None)["total"] == 0
    api("GET", PATH + "/latest", 404, None)

    Category, Subcategory = RankingCategory, RankingSubcategory

    with new_session() as s:
        s.scalar(select(StudentProfile).where(StudentProfile.user_id == ids["s1"])).codeforces_handle = "cf1"
        # inserted out of order on purpose
        for y, m in ((2026, 11), (2025, 12), (2026, 2)):
            s.add(MonthlyRanking(year=y, month=m))
        s.flush()
        r = s.scalar(select(MonthlyRanking).where(MonthlyRanking.month == 11)).id
        for c_, b, p, w in (
            (Category.TOP_CONTESTANT, Subcategory.FRESHER, 1, "s1"),
            (Category.TOP_SOLVER, Subcategory.GENERAL, 1, "s2"),
            (Category.TOP_SOLVER, Subcategory.FRESHER, 2, "s2"),
            (Category.TOP_SOLVER, Subcategory.FRESHER, 1, "s1"),
        ):
            s.add(
                RankingEntry(
                    monthly_ranking_id=r, category=c_, subcategory=b, position=p, student_id=ids[w], score=5
                )
            )
        s.commit()

    z = api("GET", PATH, 200, None)
    assert [i["name"] for i in z["items"]] == [
        "November 2026",
        "February 2026",
        "December 2025",
    ] and "entries" not in z["items"][0]

    assert [i["month"] for i in api("GET", PATH + "?size=2&page=2", 200, None)["items"]] == [12]

    query_count = [0]
    event.listen(engine, "before_cursor_execute", lambda *a: query_count.__setitem__(0, query_count[0] + 1))

    latest = api("GET", PATH + "/latest", 200, None)
    assert query_count[0] == 4, query_count

    assert latest["name"] == "November 2026" and [
        (x["category"], x["subcategory"], x["position"]) for x in latest["entries"]
    ] == [
        ("TOP_SOLVER", "FRESHER", 1),
        ("TOP_SOLVER", "FRESHER", 2),
        ("TOP_SOLVER", "GENERAL", 1),
        ("TOP_CONTESTANT", "FRESHER", 1),
    ]

    assert latest["entries"][0]["student"] == {
        "id": ids["s1"],
        "name": "s1",
        "profile_picture": "p",
        "codeforces_handle": "cf1",
    }

    assert api("GET", PATH + "/2026/11", 200, None) == latest
    assert api("GET", PATH + "/2025/12", 200, None)["entries"] == []
    api("GET", PATH + "/2026/3", 404, None)
    api("GET", PATH + "/2026/13", 422, None)
    api("GET", PATH + "/x/1", 422, None)
