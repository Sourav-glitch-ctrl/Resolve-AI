from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.api.dependencies import (
    get_current_user,
    get_db,
)
from backend.app.core.security import (
    DUMMY_HASH,
    OAUTH_PASSWORD_SENTINEL,
    create_access_token,
    hash_password,
    verify_password,
)
from backend.app.models.user import User
from backend.app.schemas.auth import (
    AppleAuthRequest,
    AuthProvidersResponse,
    GoogleAuthRequest,
    MessageResponse,
    PasswordChangeRequest,
    TokenResponse,
    UserProfileUpdate,
    UserRegister,
    UserResponse,
)
from backend.app.services.oauth_service import (
    get_provider_config,
    verify_apple_id_token,
    verify_google_id_token,
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


# User Registration

@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201
)
def register(
    data: UserRegister,
    db: Session = Depends(get_db)
):

    email = str(data.email).lower()

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    user = User(
        name=data.name,
        email=email,
        password_hash=hash_password(data.password),
        role="user"
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Unable to register this email"
        )

    return user


# User Login

@router.post(
    "/login",
    response_model=TokenResponse
)
def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):

    email = form.username.strip().lower()

    user = db.query(User).filter(
        User.email == email
    ).first()

    active = (
        user is not None
        and user.password_hash not in ("!disabled", OAUTH_PASSWORD_SENTINEL)
    )
    stored_hash = user.password_hash if active else DUMMY_HASH
    valid = verify_password(form.password, stored_hash)

    if not active or not valid:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = create_access_token(user.id)

    return {
        "access_token": token,
        "token_type": "bearer"
    }


def _issue_oauth_session(db: Session, *, email: str, name: str) -> dict:
    user = db.query(User).filter(User.email == email).first()

    if user:
        if user.password_hash == "!disabled":
            raise HTTPException(
                status_code=403,
                detail="This account is disabled."
            )
    else:
        user = User(
            name=name[:100] or "User",
            email=email,
            password_hash=OAUTH_PASSWORD_SENTINEL,
            role="user",
        )
        try:
            db.add(user)
            db.commit()
            db.refresh(user)
        except IntegrityError:
            db.rollback()
            user = db.query(User).filter(User.email == email).first()
            if not user or user.password_hash == "!disabled":
                raise HTTPException(
                    status_code=409,
                    detail="Unable to sign in with this account."
                )

    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer",
    }


@router.get(
    "/providers",
    response_model=AuthProvidersResponse
)
def get_auth_providers():
    return get_provider_config()


@router.post(
    "/google",
    response_model=TokenResponse
)
def login_with_google(
    data: GoogleAuthRequest,
    db: Session = Depends(get_db)
):
    try:
        identity = verify_google_id_token(data.id_token)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc))

    return _issue_oauth_session(db, email=identity["email"], name=identity["name"])


@router.post(
    "/apple",
    response_model=TokenResponse
)
def login_with_apple(
    data: AppleAuthRequest,
    db: Session = Depends(get_db)
):
    try:
        identity = verify_apple_id_token(data.id_token, provided_name=data.name)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc))

    return _issue_oauth_session(db, email=identity["email"], name=identity["name"])


# Current Logged-in User

@router.get(
    "/me",
    response_model=UserResponse
)
def get_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user


# Update profile name and preferences

@router.patch(
    "/me",
    response_model=UserResponse
)
def update_profile(
    data: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    updates = data.model_dump(exclude_unset=True)
    if not updates:
        return current_user

    user = db.get(User, current_user.id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    for field, value in updates.items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)
    return user


# Change password

@router.post(
    "/change-password",
    response_model=MessageResponse
)
def change_password(
    data: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    user = db.get(User, current_user.id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    if user.password_hash == "!disabled":
        raise HTTPException(
            status_code=403,
            detail="This account is disabled."
        )

    # First-time password setup for Google/Apple OAuth accounts
    if user.password_hash == OAUTH_PASSWORD_SENTINEL:
        user.password_hash = hash_password(data.new_password)
        db.commit()
        return {
            "message": "Password set successfully. You can now sign in with email and password too."
        }

    if not data.current_password:
        raise HTTPException(
            status_code=400,
            detail="Current password is required."
        )

    if not verify_password(data.current_password, user.password_hash):
        raise HTTPException(
            status_code=400,
            detail="Current password is incorrect."
        )

    if data.current_password == data.new_password:
        raise HTTPException(
            status_code=400,
            detail="New password must be different from your current password."
        )

    user.password_hash = hash_password(data.new_password)
    db.commit()

    return {"message": "Password updated successfully."}
