from collections import Counter
from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.models.escalation import TicketEscalation
from backend.app.models.feedback import Feedback
from backend.app.models.knowledge_base import KnowledgeBase
from backend.app.models.organization import OrganizationMember
from backend.app.models.ticket import Ticket
from backend.app.models.user import User


def build_org_analytics(db: Session, organization_id: int) -> dict:
    tickets = db.query(Ticket).filter(
        Ticket.organization_id == organization_id
    ).all()
    ticket_ids = [t.id for t in tickets]

    members = (
        db.query(OrganizationMember, User)
        .join(User, User.id == OrganizationMember.user_id)
        .filter(OrganizationMember.organization_id == organization_id)
        .all()
    )

    escalations = db.query(TicketEscalation).filter(
        TicketEscalation.organization_id == organization_id
    ).all()

    kb_entries = db.query(
        KnowledgeBase.document_id,
        KnowledgeBase.source_type,
    ).filter(
        KnowledgeBase.organization_id == organization_id,
        KnowledgeBase.visibility == "organization",
    ).all()

    feedback_rows = (
        db.query(Feedback)
        .filter(Feedback.ticket_id.in_(ticket_ids))
        .all()
        if ticket_ids
        else []
    )

    total_tickets = len(tickets)
    verified_tickets = sum(1 for t in tickets if t.is_verified)
    escalated_tickets = sum(1 for t in tickets if t.is_escalated)
    grounded_tickets = sum(
        1
        for t in tickets
        if t.response_source in ("org_kb", "verified_kb", "rag")
    )
    resolved_escalations = sum(
        1 for e in escalations if e.status in ("resolved", "closed")
    )
    open_escalations = sum(
        1 for e in escalations if e.status in ("open", "in_progress")
    )

    helpful_count = sum(1 for f in feedback_rows if f.decision == "helpful")
    total_feedback = len(feedback_rows)
    satisfaction_rate = (
        round((helpful_count / total_feedback) * 100, 1)
        if total_feedback
        else None
    )
    kb_grounded_rate = (
        round((grounded_tickets / total_tickets) * 100, 1)
        if total_tickets
        else 0.0
    )

    # Breakdowns
    category_counts = Counter(t.category or "General" for t in tickets)
    team_counts = Counter(t.assigned_team or "Technical Support" for t in tickets)
    source_counts = Counter(t.response_source or "llm_fallback" for t in tickets)
    esc_status_counts = Counter(e.status for e in escalations)
    esc_priority_counts = Counter(e.priority for e in escalations)

    kb_docs_seen: set[str] = set()
    kb_by_source: Counter[str] = Counter()
    for doc_id, src_type in kb_entries:
        key = doc_id or f"single:{src_type}"
        if doc_id:
            if doc_id not in kb_docs_seen:
                kb_docs_seen.add(doc_id)
                kb_by_source[src_type] += 1
        else:
            kb_by_source[src_type] += 1

    # 14-day daily ticket trend
    today = datetime.now(timezone.utc).date()
    day_counts: Counter = Counter()
    for t in tickets:
        if t.created_at:
            dt = t.created_at.date() if hasattr(t.created_at, "date") else None
            if dt:
                day_counts[dt] += 1

    daily_trend = []
    for offset in range(13, -1, -1):
        day = today - timedelta(days=offset)
        daily_trend.append({
            "date": day.isoformat(),
            "label": day.strftime("%b %d"),
            "count": day_counts.get(day, 0),
        })

    # Tickets per member
    tickets_by_user = Counter(t.user_id for t in tickets)
    top_members = sorted(
        [
            {
                "user_id": u.id,
                "name": u.name,
                "email": u.email,
                "role": m.role,
                "ticket_count": tickets_by_user.get(u.id, 0),
            }
            for m, u in members
        ],
        key=lambda x: (-x["ticket_count"], x["name"].lower()),
    )[:8]

    return {
        "overview": {
            "total_tickets": total_tickets,
            "verified_tickets": verified_tickets,
            "escalated_tickets": escalated_tickets,
            "open_escalations": open_escalations,
            "resolved_escalations": resolved_escalations,
            "kb_grounded_rate": kb_grounded_rate,
            "satisfaction_rate": satisfaction_rate,
            "total_feedback": total_feedback,
            "member_count": len(members),
            "kb_document_count": len(kb_docs_seen) or len(kb_entries),
            "kb_chunk_count": len(kb_entries),
        },
        "by_category": [
            {"label": k, "count": v}
            for k, v in category_counts.most_common(8)
        ],
        "by_team": [
            {"label": k, "count": v}
            for k, v in team_counts.most_common(8)
        ],
        "by_source": [
            {"label": k, "count": v}
            for k, v in source_counts.most_common()
        ],
        "kb_by_source": [
            {"label": k, "count": v}
            for k, v in kb_by_source.most_common()
        ],
        "escalations_by_status": [
            {"label": k, "count": v}
            for k, v in esc_status_counts.items()
        ],
        "escalations_by_priority": [
            {"label": k, "count": v}
            for k, v in esc_priority_counts.items()
        ],
        "daily_trend": daily_trend,
        "top_members": top_members,
    }
