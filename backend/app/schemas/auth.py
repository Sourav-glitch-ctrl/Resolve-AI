from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)


ThemeOption = Literal["light", "dark", "premium"]
ResponseStyleOption = Literal["concise", "balanced", "detailed"]


class UserRegister(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(
        min_length=2,
        max_length=100
    )

    email: EmailStr = Field(max_length=255)
    password: str = Field(
        min_length=12,
        max_length=128
    )


class UserProfileUpdate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=100
    )
    preferred_theme: ThemeOption | None = None
    response_style: ResponseStyleOption | None = None
    auto_include_context: bool | None = None
    save_verified_to_kb: bool | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("Name cannot be empty.")
        return value


class PasswordChangeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str | None = Field(
        default=None,
        max_length=128
    )
    new_password: str = Field(
        min_length=12,
        max_length=128
    )


class MessageResponse(BaseModel):
    message: str


class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    preferred_theme: ThemeOption = "light"
    response_style: ResponseStyleOption = "balanced"
    auto_include_context: bool = False
    save_verified_to_kb: bool = True
    has_password: bool = True

    model_config = ConfigDict(
        from_attributes=True
    )


class TokenResponse(BaseModel):
    access_token: str
    token_type: str


class GoogleAuthRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id_token: str = Field(min_length=10, max_length=10000)


class AppleAuthRequest(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    id_token: str = Field(min_length=10, max_length=10000)
    name: str | None = Field(default=None, max_length=100)


class OAuthProviderInfo(BaseModel):
    enabled: bool
    client_id: str | None = None
    redirect_uri: str | None = None


class AuthProvidersResponse(BaseModel):
    google: OAuthProviderInfo
    apple: OAuthProviderInfo
