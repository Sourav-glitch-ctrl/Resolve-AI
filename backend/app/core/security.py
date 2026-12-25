import os
import jwt

from pathlib import Path
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from pwdlib import PasswordHash

BASE_DIR = Path(__file__).resolve().parents[3]

load_dotenv(BASE_DIR / ".env")
load_dotenv(BASE_DIR / "backend" / ".env")


SECRET_KEY = os.getenv("JWT_SECRET_KEY")

ALGORITHM = "HS256"

EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
)


if not SECRET_KEY or len(SECRET_KEY) < 32:
    raise ValueError("A strong JWT_SECRET_KEY is required.")


password_hasher = PasswordHash.recommended()

DUMMY_HASH = password_hasher.hash("dummy-password")

OAUTH_PASSWORD_SENTINEL = "!oauth"


def hash_password(password):

    return password_hasher.hash(password)


def verify_password(password, hashed_password):

    return password_hasher.verify(
        password,
        hashed_password
    )


def create_access_token(user_id):

    now = datetime.now(timezone.utc)

    expiry = now + timedelta(
        minutes=EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": expiry
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def decode_access_token(token):

    return jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
        options={"require": ["sub", "exp"]}
    )
