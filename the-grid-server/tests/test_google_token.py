import time

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from google.auth import crypt, jwt
from google.oauth2 import id_token

from app.config import settings
from app.core.security import InvalidToken, verify_google_token


def test_google_token_times(monkeypatch):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private = key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL, serialization.NoEncryption(),
    )
    public = key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    monkeypatch.setattr(id_token, "_fetch_certs", lambda *_: {"k": public})
    monkeypatch.setattr(settings, "google_client_id", "ours")

    def token(issued_in=0, **changes):
        now = int(time.time()) + issued_in
        claims = {
            "iss": "https://accounts.google.com", "aud": "ours", "email": "a@x.com", "email_verified": True,
            "iat": now, "exp": now + 3600, **changes,
        }
        return jwt.encode(crypt.RSASigner.from_string(private, "k"), claims).decode()

    assert verify_google_token(token())["email"] == "a@x.com"
    assert verify_google_token(token(issued_in=6))  # this computer's clock is a little behind Google's

    for bad in (token(issued_in=60), token(issued_in=-3700), token(aud="other"), token(email_verified=False)):
        with pytest.raises(InvalidToken):
            verify_google_token(bad)
