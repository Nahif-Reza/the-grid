import secrets
from pathlib import Path

from app.config import settings


# The first bytes of each allowed type. The file's own name and content type can be faked.
# SVG is left out on purpose: it can contain scripts.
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
    """Save an image or a PDF and return its public URL. None if it is any other type."""
    # shortcut: files are on this server's disk, move to cloud storage when there is more than one server
    extension = _extension(content)
    if extension is None:
        return None
    name = secrets.token_urlsafe(16) + extension  # can't be guessed, and never the user's own file name
    (Path(settings.upload_dir) / name).write_bytes(content)
    return f"{settings.server_url}/uploads/{name}"
