import base64
import hashlib
import json
import os
from functools import lru_cache
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[3]
load_dotenv(BASE_DIR / ".env")
load_dotenv(BASE_DIR / "backend" / ".env")


@lru_cache(maxsize=1)
def _get_fernet() -> Fernet:
    raw_key = (
        os.getenv("INTEGRATION_ENCRYPTION_KEY")
        or os.getenv("JWT_SECRET_KEY")
    )
    if not raw_key:
        raise ValueError(
            "INTEGRATION_ENCRYPTION_KEY or JWT_SECRET_KEY is required."
        )
    digest = hashlib.sha256(raw_key.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_secret_dict(payload: dict | None) -> str | None:
    if not payload:
        return None
    serialized = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    return _get_fernet().encrypt(serialized).decode("ascii")


def decrypt_secret_dict(token: str | None) -> dict:
    if not token:
        return {}
    try:
        raw = _get_fernet().decrypt(token.encode("ascii"))
        data = json.loads(raw.decode("utf-8"))
        return data if isinstance(data, dict) else {}
    except (InvalidToken, ValueError, TypeError):
        return {}
