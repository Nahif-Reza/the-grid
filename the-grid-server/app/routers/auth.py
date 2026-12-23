from fastapi import APIRouter, status

from app.core.dependencies import DbSession
from app.schemas.auth import GoogleSignInRequest, RefreshRequest, StudentRegisterRequest, TokenOut
from app.schemas.common import MessageOut
from app.services import auth as auth_service


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/google", response_model=TokenOut)
def google_sign_in(body: GoogleSignInRequest, db: DbSession):
    return auth_service.sign_in(db, body.id_token)


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(body: StudentRegisterRequest, db: DbSession):
    return auth_service.register_student(db, body)


@router.post("/refresh", response_model=TokenOut)
def refresh(body: RefreshRequest, db: DbSession):
    return auth_service.refresh(db, body.refresh_token)


@router.post("/logout", response_model=MessageOut)
def logout(body: RefreshRequest, db: DbSession):
    auth_service.logout(db, body.refresh_token)
    return MessageOut(detail="Signed out")