from sqlalchemy import inspect, text

from backend.app.database.session import Base, engine
from backend.app.models.attachment import TicketAttachment  # noqa: F401
from backend.app.models.escalation import TicketEscalation  # noqa: F401
from backend.app.models.feedback import Feedback  # noqa: F401
from backend.app.models.followup import FollowUp  # noqa: F401
from backend.app.models.integration import OrgIntegration  # noqa: F401
from backend.app.models.knowledge_base import KnowledgeBase  # noqa: F401
from backend.app.models.organization import (  # noqa: F401
    Organization,
    OrganizationMember,
)
from backend.app.models.ticket import Ticket  # noqa: F401
from backend.app.models.user import User  # noqa: F401


MIGRATION_STATEMENTS = [
    # 17D: Chat management (rename, pin, recency ordering)
    "ALTER TABLE tickets ADD COLUMN IF NOT EXISTS title VARCHAR(120)",
    "ALTER TABLE tickets ADD COLUMN IF NOT EXISTS is_pinned BOOLEAN NOT NULL DEFAULT FALSE",
    "ALTER TABLE tickets ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()",
    "UPDATE tickets SET updated_at = COALESCE(updated_at, created_at, NOW()) WHERE updated_at IS NULL",
    # 17E: User preferences
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS preferred_theme VARCHAR(20) NOT NULL DEFAULT 'light'",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS response_style VARCHAR(20) NOT NULL DEFAULT 'balanced'",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS auto_include_context BOOLEAN NOT NULL DEFAULT FALSE",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS save_verified_to_kb BOOLEAN NOT NULL DEFAULT TRUE",
    # 18: Per-message feedback and updates
    "ALTER TABLE feedback ADD COLUMN IF NOT EXISTS followup_id INTEGER REFERENCES ticket_followups(id) ON DELETE CASCADE",
    "ALTER TABLE feedback ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()",
    "CREATE INDEX IF NOT EXISTS ix_feedback_ticket_id ON feedback (ticket_id)",
    "CREATE INDEX IF NOT EXISTS ix_feedback_followup_id ON feedback (followup_id)",
    "CREATE INDEX IF NOT EXISTS ix_feedback_user_id ON feedback (user_id)",
    # 22A-22G: Organization isolation and document grouping
    "ALTER TABLE tickets ADD COLUMN IF NOT EXISTS organization_id INTEGER REFERENCES organizations(id) ON DELETE CASCADE",
    "ALTER TABLE tickets ADD COLUMN IF NOT EXISTS is_escalated BOOLEAN NOT NULL DEFAULT FALSE",
    "CREATE INDEX IF NOT EXISTS ix_tickets_organization_id ON tickets (organization_id)",
    "ALTER TABLE knowledge_base ADD COLUMN IF NOT EXISTS organization_id INTEGER REFERENCES organizations(id) ON DELETE CASCADE",
    "ALTER TABLE knowledge_base ADD COLUMN IF NOT EXISTS document_id VARCHAR(120)",
    "ALTER TABLE knowledge_base ADD COLUMN IF NOT EXISTS document_name VARCHAR(255)",
    "CREATE INDEX IF NOT EXISTS ix_knowledge_base_organization_id ON knowledge_base (organization_id)",
    "CREATE INDEX IF NOT EXISTS ix_knowledge_base_document_id ON knowledge_base (document_id)",
]


def apply_migrations():
    with engine.begin() as connection:
        for statement in MIGRATION_STATEMENTS:
            connection.execute(text(statement))


def init_db():
    Base.metadata.create_all(bind=engine)
    apply_migrations()

    inspector = inspect(engine)
    tables = inspector.get_table_names()

    print("Database initialized successfully!")
    print("\nAvailable tables:")
    for table in tables:
        print("-", table)


if __name__ == "__main__":
    init_db()
