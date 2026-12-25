#This table stores historical issues and the embeddings
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    func
)

from sqlalchemy.dialects.postgresql import JSONB
from pgvector.sqlalchemy import Vector

from backend.app.database.session import Base


class KnowledgeBase(Base):

    __tablename__ = "knowledge_base"

    id = Column(Integer, primary_key=True)

    issue_number = Column(
        Integer,
        unique=True,
        nullable=True
    )

    ticket_id = Column(
        Integer,
        ForeignKey("tickets.id"),
        unique=True,
        nullable=True
    )

    owner_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )

    # NULL = Personal/public baseline, non-NULL = Organization-isolated KB (22C)
    organization_id = Column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )

    # Groups chunks belonging to the same uploaded/synced document (22D, 22E, 22F)
    document_id = Column(
        String(120),
        nullable=True,
        index=True
    )

    document_name = Column(
        String(255),
        nullable=True
    )

    title = Column(Text, nullable=False)

    description = Column(Text)

    solution = Column(Text)

    labels = Column(JSONB, default=list)

    source_url = Column(Text)

    source_type = Column(
        String(30),
        nullable=False
    )

    visibility = Column(
        String(30),
        default="private",
        nullable=False
    )

    embedding = Column(
        Vector(384),
        nullable=False
    )

    embedding_model = Column(
        String(100),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )