import jwt

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

from sqlalchemy.orm import Session

from backend.app.database.session import SessionLocal
from backend.app.models.user import User
from backend.app.core.security import decode_access_token


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="auth/login"
)


def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):

    credentials_error = HTTPException(
        status_code=401,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:

        payload = decode_access_token(token)

        user_id = int(payload["sub"])

    except (jwt.InvalidTokenError, ValueError, TypeError):

        raise credentials_error

    user = db.get(User, user_id)

    if not user or user.password_hash == "!disabled":
        raise credentials_error

    return user