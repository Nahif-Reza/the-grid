import requests

from app.config import settings


_TIMEOUT = 60  # seconds


class GeminiError(Exception):
    pass


def generate(system_instruction: str, prompt: str) -> str:
    try:
        response = requests.post(
            "https://generativelanguage.googleapis.com/v1beta/interactions",
            timeout=_TIMEOUT,
            headers={"x-goog-api-key": settings.gemini_api_key, "Api-Revision": "2026-05-20"},
            json={
                "model": settings.gemini_model,
                "system_instruction": system_instruction,
                "input": prompt,
                "store": False,  # by default Google keeps every request
            },
        )
        response.raise_for_status()
        data = response.json()
    except requests.HTTPError as e:
        raise GeminiError(f"{e.response.status_code}: {e.response.text[:500]}") from e
    except (requests.RequestException, ValueError) as e:
        raise GeminiError(type(e).__name__) from e

    text = "".join(
        content.get("text", "")
        for step in data.get("steps", []) if step["type"] == "model_output"  # skips the model's thoughts
        for content in step.get("content", [])
    )
    if data.get("status") != "completed" or not text:
        raise GeminiError(f"No complete answer (status {data.get('status')})")
    return text
