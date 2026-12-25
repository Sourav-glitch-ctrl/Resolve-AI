# Encrypted external integrations per organization (22E, 22F)
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB

from backend.app.database.session import Base


class OrgIntegration(Base):

    __tablename__ = "org_integrations"
    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "provider",
            name="uq_org_integration_org_provider",
        ),
    )

    id = Column(Integer, primary_key=True)

    organization_id = Column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # "google_drive" | "github" | "jira"
    provider = Column(String(40), nullable=False)

    # Non-secret settings (folder_id, repo, base_url, project_key, email, etc.)
    config = Column(JSONB, default=dict, nullable=False)

    # Fernet-encrypted JSON blob of API tokens / OAuth secrets
    credentials_encrypted = Column(Text, nullable=True)

    enabled = Column(
        Boolean,
        default=True,
        server_default="true",
        nullable=False
    )

    last_synced_at = Column(DateTime(timezone=True), nullable=True)

    last_sync_status = Column(String(30), nullable=True)

    last_sync_message = Column(Text, nullable=True)

    last_synced_count = Column(
        Integer,
        default=0,
        server_default="0",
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
