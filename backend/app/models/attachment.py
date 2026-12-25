# This table stores image/screenshot attachments for tickets and follow-ups
from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    func,
)

from backend.app.database.session import Base


class TicketAttachment(Base):

    __tablename__ = "ticket_attachments"

    id = Column(Integer, primary_key=True)

    ticket_id = Column(
        Integer,
        ForeignKey("tickets.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    followup_id = Column(
        Integer,
        ForeignKey("ticket_followups.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    filename = Column(String(120), nullable=False)

    mime_type = Column(String(50), nullable=False)

    size_bytes = Column(Integer, nullable=False)

    data = Column(LargeBinary, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
