import re
from pathlib import Path

from app.main import app

ENDPOINTS = Path(__file__).parents[2] / "artifacts" / "Endpoints.md"


def test_every_documented_endpoint_exists():
    """Endpoints.md and the app must list the same endpoints."""
    documented = set(
        re.findall(
            r"^\| (GET|POST|PUT|PATCH|DELETE) \| `([^`]+)`", ENDPOINTS.read_text(encoding="utf-8"), re.M
        )
    )
    built = {(method.upper(), path) for path, methods in app.openapi()["paths"].items() for method in methods}

    # Only the names inside {} may differ, and the docs list the three SSLCommerz redirects as one row.
    def normal(routes):
        return {
            (
                m,
                re.sub(
                    r"\{\w+\}", "{}", re.sub(r"(?<=/payments/sslcommerz/)(success|fail|cancel)$", "{}", p)
                ),
            )
            for m, p in routes
        }

    assert normal(documented) == normal(built)
