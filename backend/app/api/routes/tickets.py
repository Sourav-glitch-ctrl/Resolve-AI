import json
from functools import lru_cache

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Response,
)
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from backend.app.api.dependencies import (
    get_current_user,
    get_db,
)
from backend.app.database.session import SessionLocal
from backend.app.models.attachment import TicketAttachment
from backend.app.models.feedback import Feedback
from backend.app.models.followup import FollowUp
from backend.app.models.organization import OrganizationMember
from backend.app.models.ticket import Ticket
from backend.app.models.user import User
from backend.app.schemas.ticket import (
    ConversationMessage,
    FeedbackRequest,
    FeedbackSummary,
    FollowUpRequest,
    FollowUpResponse,
    TicketCreate,
    TicketResponse,
    TicketUpdate,
)
from backend.app.services.attachment_service import validate_and_decode_attachments
from backend.app.services.conversation_service import ConversationService
from backend.app.services.knowledge_service import KnowledgeBaseService
from backend.app.services.triage_service import TriageService


router = APIRouter(
    prefix="/tickets",
    tags=["Tickets"]
)


@lru_cache(maxsize=1)
def get_triage_service():
    return TriageService()


@lru_cache(maxsize=1)
def get_conversation_service():
    return ConversationService()


@lru_cache(maxsize=1)
def get_knowledge_service():
    return KnowledgeBaseService()


def _sse(event: str, payload: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, default=str, ensure_ascii=False)}\n\n"


def _serialize_ticket(ticket: Ticket) -> dict:
    return TicketResponse.model_validate(ticket).model_dump(mode="json")


def _parse_images_or_400(raw_images) -> list[dict]:
    try:
        return validate_and_decode_attachments(raw_images)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


def _ensure_org_access(db: Session, org_id: int | None, user_id: int) -> str | None:
    """Verify membership when an organization workspace is specified. Returns role or None."""
    if org_id is None:
        return None
    membership = db.query(OrganizationMember).filter(
        OrganizationMember.organization_id == org_id,
        OrganizationMember.user_id == user_id,
    ).first()
    if not membership:
        raise HTTPException(
            status_code=403,
            detail="You are not a member of this organization.",
        )
    return membership.role


def get_authorized_ticket_user(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    """Require ownership and current membership in the ticket's workspace."""
    ticket = db.query(Ticket).filter(
        Ticket.id == ticket_id,
        Ticket.user_id == current_user.id
    ).first()

    if not ticket:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found."
        )

    _ensure_org_access(
        db,
        ticket.organization_id,
        current_user.id
    )

    return current_user


# Submit a new ticket (non-streaming)

@router.post(
    "",
    response_model=TicketResponse,
    status_code=201
)
def create_ticket(
    data: TicketCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    triage: TriageService = Depends(get_triage_service)
):
    _ensure_org_access(db, data.organization_id, current_user.id)
    images = _parse_images_or_400(data.images)

    result = triage.process(
        query=data.query,
        user_id=current_user.id,
        response_style=current_user.response_style,
        images=images,
        organization_id=data.organization_id,
    )

    ticket = db.query(Ticket).filter(
        Ticket.id == result["ticket_id"],
        Ticket.user_id == current_user.id
    ).first()

    if not ticket:
        raise HTTPException(
            status_code=500,
            detail="Saved ticket could not be retrieved."
        )

    return ticket


# Submit a new ticket with real-time SSE streaming

@router.post("/stream")
def stream_ticket(
    data: TicketCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    triage: TriageService = Depends(get_triage_service)
):
    _ensure_org_access(db, data.organization_id, current_user.id)
    images = _parse_images_or_400(data.images)
    user_id = current_user.id
    response_style = current_user.response_style
    organization_id = data.organization_id

    def event_stream():
        try:
            for event_type, payload in triage.stream_process(
                query=data.query,
                user_id=user_id,
                response_style=response_style,
                images=images,
                organization_id=organization_id,
            ):
                if event_type == "meta":
                    yield _sse("meta", payload)
                elif event_type == "token":
                    yield _sse("token", {"text": payload})
                elif event_type == "done":
                    with SessionLocal() as db:
                        ticket = db.query(Ticket).filter(
                            Ticket.id == payload["ticket_id"],
                            Ticket.user_id == user_id,
                        ).first()
                        if not ticket:
                            yield _sse("error", {"detail": "Saved ticket could not be retrieved."})
                            return
                        yield _sse("done", _serialize_ticket(ticket))
        except Exception:
            yield _sse("error", {"detail": "Unable to generate a response."})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# Retrieve personal or organization-scoped ticket history

@router.get(
    "",
    response_model=list[TicketResponse]
)
def get_tickets(
    organization_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    _ensure_org_access(db, organization_id, current_user.id)

    query = db.query(Ticket).filter(Ticket.user_id == current_user.id)
    if organization_id is None:
        query = query.filter(Ticket.organization_id.is_(None))
    else:
        query = query.filter(Ticket.organization_id == organization_id)

    return query.order_by(
        Ticket.is_pinned.desc(),
        Ticket.updated_at.desc(),
        Ticket.id.desc()
    ).all()


# Retrieve a specific ticket

@router.get(
    "/{ticket_id}",
    response_model=TicketResponse
)
def get_ticket(
    ticket_id: int,
    current_user: User = Depends(get_authorized_ticket_user),
    db: Session = Depends(get_db)
):
    ticket = db.query(Ticket).filter(
        Ticket.id == ticket_id,
        Ticket.user_id == current_user.id
    ).first()

    if not ticket:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found."
        )

    return ticket


# Rename or pin/unpin a conversation

@router.patch(
    "/{ticket_id}",
    response_model=TicketResponse
)
def update_ticket(
    ticket_id: int,
    data: TicketUpdate,
    current_user: User = Depends(get_authorized_ticket_user),
    db: Session = Depends(get_db)
):
    ticket = db.query(Ticket).filter(
        Ticket.id == ticket_id,
        Ticket.user_id == current_user.id
    ).first()

    if not ticket:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    updates = data.model_dump(exclude_unset=True)
    if "title" in updates:
        ticket.title = updates["title"]
    if "is_pinned" in updates:
        ticket.is_pinned = updates["is_pinned"]

    db.commit()
    db.refresh(ticket)
    return ticket


# Delete a conversation and clean up related rows safely

@router.delete(
    "/{ticket_id}",
    status_code=204
)
def delete_ticket(
    ticket_id: int,
    current_user: User = Depends(get_authorized_ticket_user),
    db: Session = Depends(get_db),
    kb_service: KnowledgeBaseService = Depends(get_knowledge_service)
):
    ticket = db.query(Ticket).filter(
        Ticket.id == ticket_id,
        Ticket.user_id == current_user.id
    ).first()

    if not ticket:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    try:
        db.query(TicketAttachment).filter(
            TicketAttachment.ticket_id == ticket_id
        ).delete(synchronize_session=False)

        db.query(Feedback).filter(
            Feedback.ticket_id == ticket_id
        ).delete(synchronize_session=False)

        kb_service.detach_ticket_entries(db, ticket_id, current_user.id)

        db.query(FollowUp).filter(
            FollowUp.ticket_id == ticket_id
        ).delete(synchronize_session=False)

        db.delete(ticket)
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to delete conversation."
        )

    return Response(status_code=204)


# Retrieve full conversation history with message metadata & feedback

@router.get(
    "/{ticket_id}/conversation",
    response_model=list[ConversationMessage]
)
def get_conversation(
    ticket_id: int,
    current_user: User = Depends(get_authorized_ticket_user),
    service: ConversationService = Depends(get_conversation_service)
):
    try:
        return service.get_conversation_history(
            ticket_id=ticket_id,
            user_id=current_user.id
        )
    except LookupError:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )


# Retrieve an attachment belonging to the authenticated user

@router.get("/{ticket_id}/attachments/{attachment_id}")
def get_attachment(
    ticket_id: int,
    attachment_id: int,
    current_user: User = Depends(get_authorized_ticket_user),
    db: Session = Depends(get_db)
):
    row = db.query(TicketAttachment).filter(
        TicketAttachment.id == attachment_id,
        TicketAttachment.ticket_id == ticket_id,
        TicketAttachment.user_id == current_user.id
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail="Attachment not found.")

    return Response(
        content=bytes(row.data),
        media_type=row.mime_type,
        headers={"Cache-Control": "private, no-store"},
    )


# Send follow-up (non-streaming)

@router.post(
    "/{ticket_id}/followup",
    response_model=FollowUpResponse
)
def send_followup(
    ticket_id: int,
    data: FollowUpRequest,
    current_user: User = Depends(get_authorized_ticket_user),
    service: ConversationService = Depends(get_conversation_service)
):
    images = _parse_images_or_400(data.images)
    try:
        return service.generate_followup(
            ticket_id=ticket_id,
            user_id=current_user.id,
            query=data.query,
            response_style=current_user.response_style,
            images=images,
        )
    except LookupError:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )
    except RuntimeError:
        raise HTTPException(
            status_code=502,
            detail="Unable to generate a response."
        )


# Send follow-up with real-time SSE streaming

@router.post("/{ticket_id}/followup/stream")
def stream_followup(
    ticket_id: int,
    data: FollowUpRequest,
    current_user: User = Depends(get_authorized_ticket_user),
    service: ConversationService = Depends(get_conversation_service)
):
    images = _parse_images_or_400(data.images)

    user_id = current_user.id
    response_style = current_user.response_style

    def event_stream():
        try:
            for event_type, payload in service.stream_followup(
                ticket_id=ticket_id,
                user_id=user_id,
                query=data.query,
                response_style=response_style,
                images=images,
            ):
                if event_type == "meta":
                    yield _sse("meta", payload)
                elif event_type == "token":
                    yield _sse("token", {"text": payload})
                elif event_type == "done":
                    yield _sse(
                        "done",
                        FollowUpResponse.model_validate(payload).model_dump(mode="json")
                    )
        except Exception:
            yield _sse("error", {"detail": "Unable to generate a response."})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# Submit or update feedback & optionally expand verified Knowledge Base

@router.post(
    "/{ticket_id}/feedback",
    response_model=FeedbackSummary
)
def submit_feedback(
    ticket_id: int,
    data: FeedbackRequest,
    current_user: User = Depends(get_authorized_ticket_user),
    db: Session = Depends(get_db),
    kb_service: KnowledgeBaseService = Depends(get_knowledge_service)
):
    ticket = db.query(Ticket).filter(
        Ticket.id == ticket_id,
        Ticket.user_id == current_user.id
    ).first()
    if not ticket:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    followup = None
    if data.followup_id is not None:
        followup = db.query(FollowUp).filter(
            FollowUp.id == data.followup_id,
            FollowUp.ticket_id == ticket_id
        ).first()
        if not followup:
            raise HTTPException(
                status_code=404,
                detail="Message not found."
            )

    corrected = (data.corrected_response or "").strip() or None
    comments = (data.comments or "").strip() or None

    query = db.query(Feedback).filter(
        Feedback.ticket_id == ticket_id,
        Feedback.user_id == current_user.id,
    )
    if data.followup_id is None:
        query = query.filter(Feedback.followup_id.is_(None))
    else:
        query = query.filter(Feedback.followup_id == data.followup_id)

    record = query.first()
    if record:
        record.decision = data.decision
        record.corrected_response = corrected
        record.comments = comments
    else:
        record = Feedback(
            ticket_id=ticket_id,
            followup_id=data.followup_id,
            user_id=current_user.id,
            decision=data.decision,
            corrected_response=corrected,
            comments=comments,
        )
        db.add(record)

    # Update ticket verification state when rating the initial answer
    if data.followup_id is None:
        ticket.is_verified = data.decision == "helpful" or bool(corrected)

    # In org workspaces, only org admins auto-publish verified answers to shared org KB
    org_role = _ensure_org_access(db, ticket.organization_id, current_user.id)
    can_write_kb = (
        ticket.organization_id is None
        or org_role == "admin"
    )

    should_save_kb = (
        can_write_kb
        and (
            current_user.save_verified_to_kb
            if data.save_to_kb is None
            else data.save_to_kb
        )
    )

    kb_entry_id = None
    solution_text = corrected or (
        followup.ai_response if followup else ticket.ai_response
    )

    try:
        db.flush()

        if should_save_kb and (data.decision == "helpful" or corrected) and solution_text:
            kb_entry = kb_service.save_verified_solution(
                db,
                ticket=ticket,
                followup=followup,
                user_id=current_user.id,
                solution_text=solution_text,
                organization_id=ticket.organization_id,
            )
            kb_entry_id = kb_entry.id
        elif can_write_kb and data.decision == "not_helpful" and not corrected:
            kb_service.remove_verified_solution(
                db,
                ticket_id=ticket_id,
                followup_id=data.followup_id,
                user_id=current_user.id,
                organization_id=ticket.organization_id,
            )
        else:
            existing_entry = kb_service.get_entry_for_target(
                db,
                ticket_id=ticket_id,
                followup_id=data.followup_id,
                user_id=current_user.id,
                organization_id=ticket.organization_id,
            )
            kb_entry_id = existing_entry.id if existing_entry else None

        db.commit()
        db.refresh(record)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to save feedback."
        )

    return FeedbackSummary(
        id=record.id,
        ticket_id=record.ticket_id,
        followup_id=record.followup_id,
        decision=record.decision,
        corrected_response=record.corrected_response,
        comments=record.comments,
        saved_to_kb=kb_entry_id is not None,
        kb_entry_id=kb_entry_id,
        updated_at=record.updated_at,
    )


# Retrieve feedback entries for a conversation

@router.get(
    "/{ticket_id}/feedback",
    response_model=list[FeedbackSummary]
)
def get_ticket_feedback(
    ticket_id: int,
    current_user: User = Depends(get_authorized_ticket_user),
    db: Session = Depends(get_db),
    kb_service: KnowledgeBaseService = Depends(get_knowledge_service)
):
    ticket = db.query(Ticket).filter(
        Ticket.id == ticket_id,
        Ticket.user_id == current_user.id
    ).first()
    if not ticket:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    rows = db.query(Feedback).filter(
        Feedback.ticket_id == ticket_id,
        Feedback.user_id == current_user.id
    ).order_by(Feedback.id.asc()).all()

    summaries = []
    for row in rows:
        entry = kb_service.get_entry_for_target(
            db,
            ticket_id=ticket_id,
            followup_id=row.followup_id,
            user_id=current_user.id,
            organization_id=ticket.organization_id,
        )
        summaries.append(
            FeedbackSummary(
                id=row.id,
                ticket_id=row.ticket_id,
                followup_id=row.followup_id,
                decision=row.decision,
                corrected_response=row.corrected_response,
                comments=row.comments,
                saved_to_kb=entry is not None,
                kb_entry_id=entry.id if entry else None,
                updated_at=row.updated_at,
            )
        )
    return summaries
