import requests


_TIMEOUT = 20  # seconds


class CodeforcesError(Exception):
    pass


def get_recent_solves(handle: str, limit: int) -> list[dict]:
    """The last `limit` different problems this handle solved, newest first, as Codeforces problem objects."""
    try:
        response = requests.get("https://codeforces.com/api/user.status", timeout=_TIMEOUT, params={
            "handle": handle,
            "from": 1,
            "count": 1000,  # submissions, not solves: most people need several tries per problem
        })
        data = response.json()  # a wrong handle is a 400 with a JSON body, so the status isn't checked
    except (requests.RequestException, ValueError) as e:
        raise CodeforcesError(type(e).__name__) from e
    if data.get("status") != "OK":
        raise CodeforcesError(data.get("comment", "unknown error"))

    solves = {}
    for submission in data["result"]:
        if submission.get("verdict") == "OK":
            problem = submission["problem"]
            solves.setdefault((problem.get("contestId"), problem["index"]), problem)
    return list(solves.values())[:limit]
