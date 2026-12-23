from datetime import datetime, timedelta, timezone 

from fastapi import HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session 

from app.config import settings
from app.core.security import (InvalidToken, create_access_token, hash_token, new_refresh_token, verify_google_token)
from app.models import RefreshToken, StudentProfile, User, UserRole
from app.models.enums import Role
from app.schemas.auth import StudentRegisterRequest, TokenOut


_DUPLICATE_MESSAGES = {
    "student_id": "This Student ID is already registered",
    "codeforces_handle": "This Codeforces handle is already used by another account",
    "vjudge_handle": "This Vjudge handle is already used by another account",
    "email": "This Google account is already registered. Sign in instead.",
}


def _google_email(token: str) -> tuple[str, dict]:
    try: 
        claims = verify_google_token(token)
    except InvalidToken:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Google Sign In Failed")

    return claims["email"].lower(), claims 


def _find_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(func.lower(User.email) == email))


def issue_tokens(db: Session, user_id: int) -> TokenOut:
    refresh_token = new_refresh_token()
    access_token = create_access_token(user_id)

    db.add(
        RefreshToken(
            user_id=user_id,
            token_hash=hash_token(refresh_token),
            expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_days)
        )
    )
    db.commit()

    return TokenOut(access_token=access_token, refresh_token=refresh_token)


def sign_in(db: Session, id_token: str) -> TokenOut:
    email, _ = _google_email(id_token)
    user = _find_by_email(db, email)

    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No account for this Google email. Register first.")

    return issue_tokens(db, user.id)


def register_student(db: Session, body: StudentRegisterRequest) -> TokenOut:
    email, claims = _google_email(body.id_token)

    if _find_by_email(db, email):
        raise HTTPException(status.HTTP_409_CONFLICT, _DUPLICATE_MESSAGES["email"])

    user = User(
        email=email,
        name=body.name,
        gender=body.gender,
        phone_number=body.phone_number,
        profile_picture=claims.get("picture") or settings.default_profile_picture,
    )

    user.student_profile = StudentProfile(
        student_id=body.student_id,
        codeforces_handle=body.codeforces_handle,
        vjudge_handle=body.vjudge_handle,
    )

    user.user_roles.append(UserRole(role=Role.STUDENT))

    db.add(user)

    try:
        db.flush()
    except IntegrityError as e:
        db.rollback()
        constraint = getattr(e.orig.diag, "constraint_name", None) or ""
        message = next((m for col, m in _DUPLICATE_MESSAGES.items() if col in constraint), "Already registered")
        raise HTTPException(status.HTTP_409_CONFLICT, message)
    
    return issue_tokens(db, user.id)


def refresh(db: Session, refresh_token: str) -> TokenOut:
    now = datetime.now(timezone.utc)
    row = db.scalar(
        select(RefreshToken)
        .where(RefreshToken.token_hash == hash_token(refresh_token))
        .with_for_update()
    )

    if row is None or row.revoked_at is not None or row.expires_at <= now:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired refresh token")
    row.revoked_at = now 
    return issue_tokens(db, row.user_id)


def logout(db: Session, refresh_token: str) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.token_hash == hash_token(refresh_token), RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(timezone.utc))
    )
    db.commit()