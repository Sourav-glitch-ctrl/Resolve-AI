import os
from functools import lru_cache
from pathlib import Path

import jwt
from dotenv import load_dotenv
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from jwt import PyJWKClient


BASE_DIR = Path(__file__).resolve().parents[3]
load_dotenv(BASE_DIR / ".env")
load_dotenv(BASE_DIR / "backend" / ".env")

APPLE_JWKS_URL = "https://appleid.apple.com/auth/keys"
APPLE_ISSUER = "https://appleid.apple.com"
GOOGLE_ISSUERS = ("accounts.google.com", "https://accounts.google.com")


def get_google_client_id() -> str:
    return os.getenv("GOOGLE_CLIENT_ID", "").strip()


def get_apple_client_id() -> str:
    return os.getenv("APPLE_CLIENT_ID", "").strip()


def get_apple_redirect_uri() -> str:
    return os.getenv("APPLE_REDIRECT_URI", "").strip()


def get_provider_config() -> dict:
    google_id = get_google_client_id()
    apple_id = get_apple_client_id()
    apple_redirect = get_apple_redirect_uri()
    return {
        "google": {
            "enabled": bool(google_id),
            "client_id": google_id or None,
        },
        "apple": {
            "enabled": bool(apple_id),
            "client_id": apple_id or None,
            "redirect_uri": apple_redirect or None,
        },
    }


@lru_cache(maxsize=1)
def _get_apple_jwk_client() -> PyJWKClient:
    return PyJWKClient(APPLE_JWKS_URL, cache_keys=True, lifespan=3600)


def verify_google_id_token(token: str) -> dict:
    client_id = get_google_client_id()
    if not client_id:
        raise RuntimeError(
            "Google sign-in is not configured yet. Add GOOGLE_CLIENT_ID to backend/.env."
        )

    try:
        claims = google_id_token.verify_oauth2_token(
            token,
            google_requests.Request(),
            audience=client_id,
        )
    except Exception as exc:
        raise ValueError("Invalid or expired Google sign-in token.") from exc

    if claims.get("iss") not in GOOGLE_ISSUERS:
        raise ValueError("Invalid Google token issuer.")

    email = (claims.get("email") or "").strip().lower()
    if not email or not claims.get("email_verified"):
        raise ValueError("Google account email must be verified.")

    name = (claims.get("name") or "").strip() or email.split("@", 1)[0]
    return {
        "email": email,
        "name": name[:100],
    }


def verify_apple_id_token(token: str, provided_name: str | None = None) -> dict:
    client_id = get_apple_client_id()
    if not client_id:
        raise RuntimeError(
            "Apple sign-in is not configured yet. Add APPLE_CLIENT_ID to backend/.env."
        )

    try:
        signing_key = _get_apple_jwk_client().get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=client_id,
            issuer=APPLE_ISSUER,
            options={"require": ["sub", "exp", "iss", "aud"]},
        )
    except jwt.InvalidTokenError as exc:
        raise ValueError("Invalid or expired Apple sign-in token.") from exc
    except Exception as exc:
        raise ValueError("Unable to verify Apple sign-in token.") from exc

    email = (claims.get("email") or "").strip().lower()
    email_verified = claims.get("email_verified", False)
    if isinstance(email_verified, str):
        email_verified = email_verified.lower() == "true"

    if not email or not email_verified:
        raise ValueError("Apple account email must be verified.")

    clean_name = (provided_name or "").strip() or email.split("@", 1)[0] or "Apple User"
    return {
        "email": email,
        "name": clean_name[:100],
    }
