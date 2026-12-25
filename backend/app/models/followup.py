from sqlalchemy import (
    Column,
    Integer,
    Text,
    DateTime,
    ForeignKey
)

from sqlalchemy.sql import func

from backend.app.database.session import Base


class FollowUp(Base):

    __tablename__ = "ticket_followups"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    ticket_id = Column(
        Integer,
        ForeignKey(
            "tickets.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    query = Column(
        Text,
        nullable=False
    )

    ai_response = Column(
        Text,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )