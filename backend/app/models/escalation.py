# Unresolved ticket escalations to organization IT support team (22G)
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)

from backend.app.database.session import Base


class TicketEscalation(Base):

    __tablename__ = "ticket_escalations"

    id = Column(Integer, primary_key=True)

    organization_id = Column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    ticket_id = Column(
        Integer,
        ForeignKey("tickets.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True
    )

    requested_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    assigned_to = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )

    # "low" | "medium" | "high" | "critical"
    priority = Column(
        String(20),
        default="medium",
        server_default="medium",
        nullable=False
    )

    # "open" | "in_progress" | "resolved" | "closed"
    status = Column(
        String(30),
        default="open",
        server_default="open",
        nullable=False
    )

    reason = Column(Text, nullable=False)

    resolution_notes = Column(Text, nullable=True)

    save_resolution_to_kb = Column(
        Boolean,
        default=True,
        server_default="true",
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    resolved_at = Column(DateTime(timezone=True), nullable=True)
