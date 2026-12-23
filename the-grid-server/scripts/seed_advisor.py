"""Create the first Advisor (requirements §2: seeded by the developer).

Run from the-grid-server:
    .\\.venv\\Scripts\\python -m scripts.seed_advisor advisor@iubat.edu "Dr Name" MALE
"""
import argparse

from app.database.connection import SessionLocal
from app.models.enums import Gender
from app.schemas.roles import AdvisorCreate
from app.services.roles import create_advisor

parser = argparse.ArgumentParser()
parser.add_argument("email")
parser.add_argument("name")
parser.add_argument("gender", choices=[g.value for g in Gender])
args = parser.parse_args()

with SessionLocal() as db:
    row = create_advisor(db, AdvisorCreate(email=args.email, name=args.name, gender=args.gender), by=None)
    print(f"Advisor created: user id {row.user_id}, {args.email}. Sign in with that Google account.")
