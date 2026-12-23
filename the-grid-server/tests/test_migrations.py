from pathlib import Path

from alembic.config import Config

from alembic import command
from app.config import settings

SERVER = Path(__file__).parents[1]


def test_migrations_match_the_models(tmp_path, monkeypatch):
    """Fails if a model changed without a migration, or if a migration can't be undone."""
    monkeypatch.setattr(settings, "database_url", f"sqlite:///{tmp_path / 'test.db'}")
    config = Config(SERVER / "alembic.ini")
    config.set_main_option("script_location", str(SERVER / "alembic"))
    command.upgrade(config, "head")
    command.check(config)
    command.downgrade(config, "base")
