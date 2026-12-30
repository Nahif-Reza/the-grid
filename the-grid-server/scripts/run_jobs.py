"""Run every scheduled job once. Each job looks for work that is due, so extra or missed runs do no harm.

Run from the-grid-server, every 5 minutes (cron on Linux, Task Scheduler on Windows):
    .\\.venv\\Scripts\\python -m scripts.run_jobs
"""
import logging

from sqlalchemy import func, select

from app.database.connection import SessionLocal
from app.services.bans import end_expired_bans
from app.services.rankings import publish_monthly_ranking
from app.services.reminders import send_contest_passwords, send_event_reminders
from app.services.scopes import remove_expired_scopes
from app.services.semesters import close_ended_sessions
from app.services.standings import sync_standings
from app.services.trainer_invitations import expire_invitations

JOBS = [
    send_contest_passwords,  # first: it can't wait
    end_expired_bans,
    remove_expired_scopes,
    expire_invitations,
    close_ended_sessions,
    send_event_reminders,
    sync_standings,
    publish_monthly_ranking,  # last: it can take many minutes
]


def run(job) -> None:
    with SessionLocal() as lock, SessionLocal() as db:
        # Skip a job that the previous run is still doing. Postgres frees the lock if this process dies.
        if lock.scalar(select(func.pg_try_advisory_xact_lock(func.hashtext(job.__name__)))):
            job(db)
        else:
            logging.info("%s is still running, skipped", job.__name__)


def main() -> None:
    for job in JOBS:
        try:
            run(job)
        except Exception:  # one broken job must not stop the others
            logging.exception("%s failed", job.__name__)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    main()
