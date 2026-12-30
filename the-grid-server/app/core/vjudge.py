import requests


_TIMEOUT = 30  # seconds
_WRONG_TRY_PENALTY = 20  # minutes


class VjudgeError(Exception):
    pass


def _problem_name(index: int) -> str:
    """0 is A, 25 is Z, 26 is AA."""
    name = ""
    index += 1
    while index:
        index, letter = divmod(index - 1, 26)
        name = chr(ord("A") + letter) + name
    return name


def get_standings(contest_id: int) -> list[dict]:
    """The same rows as codeforces.get_standings, with the usual ICPC penalty in minutes."""
    # shortcut: Vjudge has no public API and this is the page its own ranklist loads, fix it here if they change it
    try:
        response = requests.get(f"https://vjudge.net/contest/rank/single/{contest_id}", timeout=_TIMEOUT)
        response.raise_for_status()
        data = response.json()  # a contest that doesn't exist is an empty page
    except (requests.RequestException, ValueError) as e:
        raise VjudgeError(type(e).__name__) from e

    problems = {participant_id: {} for participant_id in data["participants"]}
    for participant_id, index, accepted, seconds, *_ in sorted(data["submissions"], key=lambda s: s[3]):
        if seconds * 1000 > data["length"]:
            continue
        cells = problems[str(participant_id)]
        cell = cells.setdefault(index, {
            "problem": _problem_name(index), "solved": False, "wrong_tries": 0, "time": None,
        })
        if cell["solved"]:
            continue
        if accepted:
            cell.update(solved=True, time=seconds)
        else:
            cell["wrong_tries"] += 1

    rows = []
    for participant_id, cells in problems.items():
        solved = [cell for cell in cells.values() if cell["solved"]]
        penalty = sum(cell["time"] // 60 + _WRONG_TRY_PENALTY * cell["wrong_tries"] for cell in solved)
        rows.append({
            "handle": data["participants"][participant_id]["name"],
            "place": (-len(solved), penalty),
            "solved": len(solved),
            "penalty": penalty,
            "details": [cells[index] for index in sorted(cells)],
        })
    return rows
