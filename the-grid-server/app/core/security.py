import hashlib
import secrets
from datetime import datetime, timedelta, timezone 


import jwt 
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token

from app.config import settings
from app.schemas.auth import TokenPayload


ALGORITHM = "HS256"
_google_request = google_requests.Request()


class InvalidToken(Exception):
    pass


def verify_google_token(token: str) -> dict:
    try:
        # A computer's clock is often a few seconds behind, and a new token would then look like it is from the future.
        claims = google_id_token.verify_oauth2_token(
            token, _google_request, settings.google_client_id, clock_skew_in_seconds=10,
        )
    except ValueError as e:
        raise InvalidToken(str(e)) from e 

    if not claims.get("email_verified"):
        raise InvalidToken("Google email is not verified")

    return claims
  

def create_access_token(user_id: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_minutes)
    return jwt.encode({
        "sub": str(user_id),
        "exp": expires,
    }, settings.jwt_secret, algorithm=ALGORITHM)


def decode_access_token(token: str) -> TokenPayload:
    try: 
        return TokenPayload(
            **jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
        )
    except jwt.PyJWTError as e:
        raise InvalidToken(str(e)) from e 


def new_refresh_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()