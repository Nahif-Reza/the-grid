from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.database.dependencies import get_db

from app.routers import ai, announcements, audit, auth, bans, contests, hall_of_fame, history, notifications, payments, rankings, registrations, roles, scopes, semesters, seminars, sessions, users, trainer_invitations


app = FastAPI(title="The Grid API")

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(roles.router)
app.include_router(trainer_invitations.router)
app.include_router(scopes.router)
app.include_router(semesters.router)
app.include_router(sessions.router)
app.include_router(contests.router)
app.include_router(seminars.router)
app.include_router(registrations.router)
app.include_router(payments.router)
app.include_router(rankings.router)
app.include_router(hall_of_fame.router)
app.include_router(bans.router)
app.include_router(ai.router)
app.include_router(notifications.router)
app.include_router(announcements.router)
app.include_router(history.router)
app.include_router(audit.router)

Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.client_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
