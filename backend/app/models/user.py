# This table stores user accounts, authentication details, and preferences

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Integer,
    String,
    func,
)

from backend.app.database.session import Base


class User(Base):

    __tablename__ = "users"

    id = Column(
        Integer,
        primary_key=True
    )

    name = Column(
        String(100),
        nullable=False
    )

    email = Column(
        String(255),
        unique=True,
        nullable=False
    )

    password_hash = Column(
        String(255),
        nullable=False
    )

    role = Column(
        String(30),
        default="user",
        nullable=False
    )

    preferred_theme = Column(
        String(20),
        default="light",
        server_default="light",
        nullable=False
    )

    response_style = Column(
        String(20),
        default="balanced",
        server_default="balanced",
        nullable=False
    )

    auto_include_context = Column(
        Boolean,
        default=False,
        server_default="false",
        nullable=False
    )

    save_verified_to_kb = Column(
        Boolean,
        default=True,
        server_default="true",
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    @property
    def has_password(self) -> bool:
        return bool(self.password_hash) and self.password_hash not in (
            "!disabled",
            "!oauth",
        )
