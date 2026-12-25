# Organization workspaces and role-based memberships (22A, 22B)
from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)

from backend.app.database.session import Base


class Organization(Base):

    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True)

    name = Column(String(120), nullable=False)

    slug = Column(String(140), unique=True, nullable=False, index=True)

    description = Column(Text, nullable=True)

    it_support_email = Column(String(255), nullable=True)

    invite_code = Column(String(32), unique=True, nullable=False, index=True)

    created_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )


class OrganizationMember(Base):

    __tablename__ = "organization_members"
    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "user_id",
            name="uq_org_member_org_user",
        ),
    )

    id = Column(Integer, primary_key=True)

    organization_id = Column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # "admin" | "employee"
    role = Column(
        String(30),
        default="employee",
        server_default="employee",
        nullable=False
    )

    invited_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )

    joined_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
