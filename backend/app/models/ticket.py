# This table stores tickets and their AI processed metadata and responses
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    func
)

from backend.app.database.session import Base


class Ticket(Base):

    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    # NULL = Personal workspace, non-NULL = Organization workspace (22C)
    organization_id = Column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )

    is_escalated = Column(
        Boolean,
        default=False,
        server_default="false",
        nullable=False
    )

    query = Column(Text, nullable=False)

    title = Column(String(120), nullable=True)

    ai_response = Column(Text)

    category = Column(String(100))

    assigned_team = Column(String(100))

    similarity_score = Column(Float)

    is_potential_duplicate = Column(
        Boolean,
        default=False,
        nullable=False
    )

    response_source = Column(String(50))

    status = Column(
        String(30),
        default="open",
        nullable=False
    )

    is_verified = Column(
        Boolean,
        default=False,
        nullable=False
    )

    is_pinned = Column(
        Boolean,
        default=False,
        server_default="false",
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
