from datetime import datetime, timedelta, timezone

import requests
from sqlalchemy import select

from app.config import settings
from app.core import codeforces, gemini
from app.models import AIRequest, StudentProfile


def test_ai(api, ids, new_session, monkeypatch):
    class FakeResponse:
        def __init__(s, d, code=200):
            s.d = d
            s.status_code = code
            s.text = str(d)

        def raise_for_status(s):
            if s.status_code >= 400:
                raise requests.HTTPError(response=s)

        def json(s):
            if isinstance(s.d, str):
                raise ValueError
            return s.d

    submission = lambda i, v="OK", **k: {
        "verdict": v,
        "problem": {"contestId": i, "index": "A", "name": f"P{i}", "tags": ["dp"], "rating": 800, **k},
    }

    replies = {"cf": FakeResponse({"status": "OK", "result": []}), "gm": None}
    sent = []

    good_answer = FakeResponse(
        {
            "status": "completed",
            "steps": [
                {"type": "thought", "summary": [{"type": "text", "text": "SECRET"}]},
                {
                    "type": "model_output",
                    "content": [{"type": "text", "text": "# Hi "}, {"type": "text", "text": "there"}],
                },
            ],
        }
    )

    def reply(k):
        if isinstance(replies[k], Exception):
            raise replies[k]
        return replies[k]

    def fake(k):
        def f(url, **kw):
            sent.append((url, kw))
            return reply(k)

        return staticmethod(f)

    monkeypatch.setattr(
        codeforces,
        "requests",
        type("R", (), dict(get=fake("cf"), RequestException=requests.RequestException)),
    )

    monkeypatch.setattr(
        gemini,
        "requests",
        type(
            "R",
            (),
            dict(post=fake("gm"), RequestException=requests.RequestException, HTTPError=requests.HTTPError),
        ),
    )

    PATH = "/me/ai-requests"
    INSIGHTS = {"type": "INSIGHTS"}

    api("POST", PATH, 503, "s1", INSIGHTS)
    monkeypatch.setattr(settings, "gemini_api_key", "KEY")

    api("POST", PATH, 401, None, INSIGHTS)
    api("POST", PATH, 403, "ext", INSIGHTS)
    api("POST", PATH, 403, "ban", INSIGHTS)
    api("POST", PATH, 422, "s1", {"type": "X"})
    api("POST", PATH, 409, "s1", INSIGHTS)

    with new_session() as s:
        for w in ("s1", "s2"):
            s.scalar(select(StudentProfile).where(StudentProfile.user_id == ids[w])).codeforces_handle = (
                "h" + w
            )
        s.commit()

    assert "no solved" in api("POST", PATH, 409, "s1", INSIGHTS)["detail"]

    for bad in (
        FakeResponse({"status": "FAILED", "comment": "not found"}, 400),
        FakeResponse("<html>"),
        requests.ConnectionError(),
    ):
        replies["cf"] = bad
        api("POST", PATH, 502, "s1", INSIGHTS)

    replies["cf"] = FakeResponse(
        {
            "status": "OK",
            "result": [submission(1, "WRONG_ANSWER"), submission(2), submission(2)]
            + [submission(i) for i in range(3, 80)],
        }
    )

    replies["cf"].d["result"][3]["problem"].pop("rating")
    replies["cf"].d["result"][4]["problem"].pop("contestId")

    for bad in (
        FakeResponse({"e": 1}, 429),
        FakeResponse("x"),
        requests.Timeout(),
        FakeResponse({"status": "incomplete", "steps": good_answer.d["steps"]}),
        FakeResponse({"status": "completed", "steps": []}),
    ):
        replies["gm"] = bad
        api("POST", PATH, 502, "s1", INSIGHTS)

    z = api("GET", "/me/ai-quota", 200, "s1")
    assert z["used_today"] == 0 and z["limit"] == 2 and z["resets_at"].endswith("T00:00:00+06:00"), z

    replies["gm"] = good_answer
    a = api("POST", PATH, 201, "s1", INSIGHTS)
    assert a["result"] == "# Hi there" and a["type"] == "INSIGHTS"

    u, k = sent[-1]
    payload = k["json"]
    assert (
        payload["store"] is False
        and payload["model"] == "gemini-helium"
        and k["headers"]["x-goog-api-key"] == "KEY"
    )

    lines = [l for l in payload["input"].splitlines() if l.startswith("- ")]
    assert (
        len(lines) == 50
        and lines[0] == "- 2A P2 | rating: 800 | tags: dp"
        and "unrated" in lines[1]
        and "hs1" not in str(payload)
        and "@" not in str(payload)
    ), lines[:3]

    api("POST", PATH, 201, "s1", {"type": "TOPIC_SUGGESTION"})
    assert "topics" in sent[-1][1]["json"]["input"]
    api("POST", PATH, 429, "s1", INSIGHTS)
    assert api("GET", "/me/ai-quota", 200, "s1")["used_today"] == 2

    api("POST", PATH, 201, "s2", INSIGHTS)

    assert [x["type"] for x in api("GET", PATH, 200, "s1")["items"]] == ["TOPIC_SUGGESTION", "INSIGHTS"]
    assert api("GET", PATH, 200, "ban")["total"] == 0
    api("GET", PATH, 403, "ext")
    api("GET", "/me/ai-quota", 401, None)

    with new_session() as s:
        for r in s.scalars(select(AIRequest).where(AIRequest.student_id == ids["s1"])):
            r.requested_at = datetime.now(timezone.utc) - timedelta(days=1)
        s.commit()

    api("POST", PATH, 201, "s1", INSIGHTS)
    assert api("GET", "/me/ai-quota", 200, "s1")["used_today"] == 1
