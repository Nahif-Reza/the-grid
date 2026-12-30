"""Shared test setup. Run with `python -m pytest` from the-grid-server.

Tests use an in-memory SQLite database. To use Postgres, set TEST_DATABASE_URL to an empty database
whose name ends in "_test": every table in it is dropped before each test.
"""
import os
import tempfile
from datetime import date, timedelta, timezone

# Set before the app is imported, and they win over .env: no test may reach the real database or a real service.
os.environ.update({
    "DATABASE_URL": "postgresql+psycopg://none:none@127.0.0.1:1/none",
    "GOOGLE_CLIENT_ID": "test",
    "JWT_SECRET": "test-secret-that-is-long-enough-for-hs256",
    "CLIENT_ORIGIN": "http://localhost:5173",
    "SERVER_URL": "http://localhost:8000",
    "UPLOAD_DIR": tempfile.mkdtemp(prefix="the-grid-test-uploads-"),
    "SSLCOMMERZ_STORE_ID": "",
    "SSLCOMMERZ_STORE_PASSWORD": "",
    "SSLCOMMERZ_SANDBOX": "true",
    "CODEFORCES_API_KEY": "",
    "CODEFORCES_API_SECRET": "",
    "GEMINI_API_KEY": "",
    "GEMINI_MODEL": "gemini-helium",
    "GMAIL_ADDRESS": "",
    "GMAIL_APP_PASSWORD": "",
})

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import DateTime, create_engine, event, inspect, make_url
from sqlalchemy.orm import attributes, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.database.connection import Base
from app.database.dependencies import get_db
from app.main import app
from app.models import Ban, StudentProfile, User, UserRole
from app.models.enums import BanStatus, Gender, Role, TrainerType

# (name, role, trainer type). "adv" is always user 1.
USERS = [
    ("adv", Role.ADVISOR, None),
    ("man", Role.MANAGER, None),
    ("exe", Role.EXECUTIVE, None),
    ("tr", Role.TRAINER, TrainerType.INTERNAL),
    ("tr2", Role.TRAINER, TrainerType.INTERNAL),
    ("ext", Role.TRAINER, TrainerType.EXTERNAL),
    ("s1", Role.STUDENT, None),
    ("s2", Role.STUDENT, None),
    ("ban", Role.STUDENT, None),  # a banned Student
    ("s3", Role.STUDENT, None),
    ("s4", Role.STUDENT, None),
]


@event.listens_for(Base, "load", propagate=True)
@event.listens_for(Base, "refresh", propagate=True)
def _restore_time_zones(row, *_):
    """SQLite drops time zones and Postgres doesn't, so put UTC back."""
    for column in inspect(row).mapper.column_attrs:
        value = row.__dict__.get(column.key)
        if value is not None and isinstance(column.columns[0].type, DateTime) and value.tzinfo is None:
            attributes.set_committed_value(row, column.key, value.replace(tzinfo=timezone.utc))


@pytest.fixture
def engine():
    url = os.environ.get("TEST_DATABASE_URL")
    if url:
        if not (make_url(url).database or "").endswith("_test"):
            pytest.exit("TEST_DATABASE_URL must name a database ending in _test: its tables get dropped")
        engine = create_engine(url)
        Base.metadata.drop_all(engine)
    else:
        engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
        # SQLite ignores foreign keys unless told not to.
        event.listen(engine, "connect", lambda connection, _: connection.execute("PRAGMA foreign_keys=ON"))
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def new_session(engine):
    """`with new_session() as s:` reads or changes the database directly."""
    return sessionmaker(bind=engine, autoflush=False)


@pytest.fixture
def ids(new_session) -> dict[str, int]:
    """The id of every user in USERS, by name."""
    ids = {}
    with new_session() as s:
        for name, role, trainer_type in USERS:
            user = User(email=f"{name}@x.com", name=name, gender=Gender.MALE, profile_picture="p")
            user.user_roles.append(UserRole(role=role, trainer_type=trainer_type))
            if role == Role.STUDENT:
                user.student_profile = StudentProfile(student_id=f"221{name}")
            s.add(user)
            s.flush()
            ids[name] = user.id
        s.add(Ban(
            student_id=ids["ban"], reason="d", start_date=date.today(), end_date=date.today() + timedelta(days=5),
            status=BanStatus.ACTIVE, created_by=ids["adv"],
        ))
        s.commit()
    return ids


@pytest.fixture
def client(new_session):
    def get_test_db():
        with new_session() as s:
            yield s

    app.dependency_overrides[get_db] = get_test_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def api(client, ids):
    """`api("POST", "/bans", 201, "adv", {...})`: send a request as a user, check the status, return the JSON.

    `who` is a name from USERS, and None means signed out.
    """
    def request(method: str, url: str, expected_status: int, who: str | None = "adv", body: dict | None = None):
        headers = {"Authorization": f"Bearer {create_access_token(ids[who])}"} if who else {}
        response = client.request(method, url, json=body, headers=headers)
        assert response.status_code == expected_status, (method, url, who, response.text)
        return response.json() if response.content else None

    return request
