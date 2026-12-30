import secrets
from pathlib import Path

from app.config import settings


_SIGNATURES = {
    b"\xff\xd8\xff": ".jpg",
    b"\x89PNG\r\n\x1a\n": ".png",
    b"GIF87a": ".gif",
    b"GIF89a": ".gif",
    b"%PDF-": ".pdf",
}


def _extension(content: bytes) -> str | None:
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return ".webp"
    return next((ext for signature, ext in _SIGNATURES.items() if content.startswith(signature)), None)


def save(content: bytes) -> str | None:
    extension = _extension(content)
    if extension is None:
        return None
    name = secrets.token_urlsafe(16) + extension 
    (Path(settings.upload_dir) / name).write_bytes(content)
    return f"{settings.server_url}/uploads/{name}"
