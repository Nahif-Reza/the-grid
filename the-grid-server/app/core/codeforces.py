import hashlib
import secrets
import time

import requests

from app.config import settings


_TIMEOUT = 60  # seconds: the standings of a big round are over 10 MB
_FIRST_GYM_ID = 100_000  # gym, group and mashup contests


class CodeforcesError(Exception):
    pass


def _call(method: str, **params) -> dict | list:
    try:
        response = requests.get(f"https://codeforces.com/api/{method}", timeout=_TIMEOUT, params=params)
        data = response.json()  # a wrong handle is a 400 with a JSON body, so the status isn't checked
    except (requests.RequestException, ValueError) as e:
        raise CodeforcesError(type(e).__name__) from e
    if data.get("status") != "OK":
        raise CodeforcesError(data.get("comment", "unknown error"))
    return data["result"]


def _sign(method: str, params: dict) -> dict:
    params = {**params, "apiKey": settings.codeforces_api_key, "time": int(time.time())}
    query = "&".join(f"{key}={value}" for key, value in sorted(params.items()))
    salt = secrets.token_hex(3)
    digest = hashlib.sha512(f"{salt}/{method}?{query}#{settings.codeforces_api_secret}".encode()).hexdigest()
    return {**params, "apiSig": salt + digest}


def _problem_key(problem: dict) -> tuple:
    return problem.get("contestId"), problem["index"]


def get_recent_solves(handle: str, limit: int) -> list[dict]:
    """The last `limit` different problems this handle solved, newest first, as Codeforces problem objects."""
    solves = {}
    # The count is submissions, not solves: most people need several tries per problem.
    for submission in _call("user.status", handle=handle, **{"from": 1, "count": 1000}):
        if submission.get("verdict") == "OK":
            solves.setdefault(_problem_key(submission["problem"]), submission["problem"])
    return list(solves.values())[:limit]


def get_first_solves(handle: str, start: float, end: float) -> list[dict]:
    """The problems this handle solved for the first time between two Unix times."""
    first = {}
    for submission in _call("user.status", handle=handle):  # newest first, so the oldest solve is kept
        if submission.get("verdict") == "OK":
            first[_problem_key(submission["problem"])] = submission
    return [s["problem"] for s in first.values() if start <= s["creationTimeSeconds"] < end]


def get_rating_changes(handle: str, start: float, end: float) -> list[int]:
    """The rating change of each rated contest between two Unix times."""
    return [
        change["newRating"] - change["oldRating"]
        for change in _call("user.rating", handle=handle)
        if start <= change["ratingUpdateTimeSeconds"] < end
    ]


def get_standings(contest_id: int) -> list[dict]:
    """Every participant's handle, place, problems solved, penalty and per-problem details."""
    params = {"contestId": contest_id}
    # Codeforces refuses extra parameters, even a signature, for its normal contests.
    if contest_id >= _FIRST_GYM_ID:
        if not settings.codeforces_api_key:
            raise CodeforcesError("gym and group contests need CODEFORCES_API_KEY")
        params = _sign("contest.standings", params)
    result = _call("contest.standings", **params)

    rows = []
    for row in result["rows"]:
        details = [
            {
                "problem": problem["index"],
                "solved": cell["points"] > 0,
                "wrong_tries": cell["rejectedAttemptCount"],
                "time": cell.get("bestSubmissionTimeSeconds"),
            }
            for problem, cell in zip(result["problems"], row["problemResults"])
        ]
        for member in row["party"]["members"]:
            rows.append({
                "handle": member["handle"],
                "place": row["rank"],
                "solved": sum(d["solved"] for d in details),
                "penalty": row["penalty"],
                "details": details,
            })
    return rows
