import re
import secrets
from datetime import datetime, timezone
from functools import lru_cache

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Response,
    UploadFile,
)
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.api.dependencies import get_current_user, get_db
from backend.app.core.crypto import encrypt_secret_dict
from backend.app.models.escalation import TicketEscalation
from backend.app.models.integration import OrgIntegration
from backend.app.models.knowledge_base import KnowledgeBase
from backend.app.models.organization import Organization, OrganizationMember
from backend.app.models.ticket import Ticket
from backend.app.models.user import User
from backend.app.schemas.organization import (
    EscalationCreateRequest,
    EscalationResponse,
    EscalationUpdateRequest,
    IntegrationResponse,
    IntegrationUpdateRequest,
    ManualOrgKnowledgeRequest,
    OrgDocumentSummary,
    OrgMemberAddRequest,
    OrgMemberResponse,
    OrgMemberUpdateRequest,
    OrganizationCreate,
    OrganizationJoinRequest,
    OrganizationResponse,
    OrganizationUpdate,
)
from backend.app.services.ingestion_service import (
    ingest_chunks,
    ingest_uploaded_file,
)
from backend.app.services.integration_service import run_integration_sync
from backend.app.services.knowledge_service import KnowledgeBaseService
from backend.app.services.org_analytics_service import build_org_analytics


router = APIRouter(
    prefix="/organizations",
    tags=["Organizations"],
)

SUPPORTED_PROVIDERS = ("google_drive", "github", "jira")


@lru_cache(maxsize=1)
def get_kb_service() -> KnowledgeBaseService:
    return KnowledgeBaseService()


def _make_slug(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60] or "org"
    return f"{base}-{secrets.token_hex(3)}"


def _make_invite_code() -> str:
    return secrets.token_urlsafe(6).replace("-", "X").replace("_", "Y")[:10].upper()


def require_org_member(
    db: Session,
    org_id: int,
    user_id: int,
) -> tuple[Organization, OrganizationMember]:
    org = db.get(Organization, org_id)
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found.")
    membership = db.query(OrganizationMember).filter(
        OrganizationMember.organization_id == org_id,
        OrganizationMember.user_id == user_id,
    ).first()
    if not membership:
        raise HTTPException(
            status_code=403,
            detail="You are not a member of this organization.",
        )
    return org, membership


def require_org_admin(
    db: Session,
    org_id: int,
    user_id: int,
) -> tuple[Organization, OrganizationMember]:
    org, membership = require_org_member(db, org_id, user_id)
    if membership.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Administrator access is required for this action.",
        )
    return org, membership


def _serialize_org(db: Session, org: Organization, role: str) -> OrganizationResponse:
    member_count = (
        db.query(func.count(OrganizationMember.id))
        .filter(OrganizationMember.organization_id == org.id)
        .scalar()
        or 0
    )
    kb_doc_count = (
        db.query(func.count(func.distinct(KnowledgeBase.document_id)))
        .filter(
            KnowledgeBase.organization_id == org.id,
            KnowledgeBase.visibility == "organization",
        )
        .scalar()
        or 0
    )
    open_esc = (
        db.query(func.count(TicketEscalation.id))
        .filter(
            TicketEscalation.organization_id == org.id,
            TicketEscalation.status.in_(("open", "in_progress")),
        )
        .scalar()
        or 0
    )
    return OrganizationResponse(
        id=org.id,
        name=org.name,
        slug=org.slug,
        description=org.description,
        it_support_email=org.it_support_email,
        invite_code=org.invite_code if role == "admin" else None,
        role=role,
        member_count=int(member_count),
        kb_document_count=int(kb_doc_count),
        open_escalations=int(open_esc),
        created_at=org.created_at,
    )


def _serialize_integration(provider: str, row: OrgIntegration | None) -> IntegrationResponse:
    if not row:
        return IntegrationResponse(
            provider=provider,
            enabled=False,
            configured=False,
            has_credentials=False,
            config={},
        )
    return IntegrationResponse(
        provider=row.provider,
        enabled=bool(row.enabled),
        configured=bool(row.config or row.credentials_encrypted),
        has_credentials=bool(row.credentials_encrypted),
        config=row.config or {},
        last_synced_at=row.last_synced_at,
        last_sync_status=row.last_sync_status,
        last_sync_message=row.last_sync_message,
        last_synced_count=int(row.last_synced_count or 0),
    )


def _serialize_escalation(db: Session, esc: TicketEscalation) -> EscalationResponse:
    ticket = db.get(Ticket, esc.ticket_id)
    requester = db.get(User, esc.requested_by)
    assignee = db.get(User, esc.assigned_to) if esc.assigned_to else None
    return EscalationResponse(
        id=esc.id,
        organization_id=esc.organization_id,
        ticket_id=esc.ticket_id,
        ticket_title=(ticket.title or ticket.query[:80]) if ticket else "Ticket",
        ticket_query=ticket.query if ticket else "",
        ticket_ai_response=ticket.ai_response if ticket else None,
        requested_by=esc.requested_by,
        requested_by_name=requester.name if requester else "Unknown",
        requested_by_email=requester.email if requester else "",
        assigned_to=esc.assigned_to,
        assigned_to_name=assignee.name if assignee else None,
        priority=esc.priority,
        status=esc.status,
        reason=esc.reason,
        resolution_notes=esc.resolution_notes,
        save_resolution_to_kb=bool(esc.save_resolution_to_kb),
        created_at=esc.created_at,
        updated_at=esc.updated_at,
        resolved_at=esc.resolved_at,
    )


# --------------------------------------------------
# 22A: Organization creation and management
# --------------------------------------------------

@router.get("", response_model=list[OrganizationResponse])
def list_my_organizations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Organization, OrganizationMember)
        .join(
            OrganizationMember,
            OrganizationMember.organization_id == Organization.id,
        )
        .filter(OrganizationMember.user_id == current_user.id)
        .order_by(Organization.name.asc())
        .all()
    )
    return [_serialize_org(db, org, member.role) for org, member in rows]


@router.post("", response_model=OrganizationResponse, status_code=201)
def create_organization(
    data: OrganizationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org = Organization(
        name=data.name,
        slug=_make_slug(data.name),
        description=data.description,
        it_support_email=str(data.it_support_email) if data.it_support_email else None,
        invite_code=_make_invite_code(),
        created_by=current_user.id,
    )
    db.add(org)
    db.flush()

    membership = OrganizationMember(
        organization_id=org.id,
        user_id=current_user.id,
        role="admin",
        invited_by=current_user.id,
    )
    db.add(membership)
    db.commit()
    db.refresh(org)
    return _serialize_org(db, org, "admin")


@router.post("/join", response_model=OrganizationResponse)
def join_organization(
    data: OrganizationJoinRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    code = data.invite_code.strip().upper()
    org = db.query(Organization).filter(Organization.invite_code == code).first()
    if not org:
        raise HTTPException(status_code=404, detail="Invalid organization invite code.")

    existing = db.query(OrganizationMember).filter(
        OrganizationMember.organization_id == org.id,
        OrganizationMember.user_id == current_user.id,
    ).first()
    if existing:
        return _serialize_org(db, org, existing.role)

    membership = OrganizationMember(
        organization_id=org.id,
        user_id=current_user.id,
        role="employee",
    )
    db.add(membership)
    db.commit()
    return _serialize_org(db, org, "employee")


@router.get("/{org_id}", response_model=OrganizationResponse)
def get_organization(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org, membership = require_org_member(db, org_id, current_user.id)
    return _serialize_org(db, org, membership.role)


@router.patch("/{org_id}", response_model=OrganizationResponse)
def update_organization(
    org_id: int,
    data: OrganizationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org, membership = require_org_admin(db, org_id, current_user.id)
    updates = data.model_dump(exclude_unset=True)
    if "name" in updates and updates["name"]:
        org.name = updates["name"]
    if "description" in updates:
        org.description = updates["description"]
    if "it_support_email" in updates:
        org.it_support_email = (
            str(updates["it_support_email"]) if updates["it_support_email"] else None
        )
    if updates.get("regenerate_invite_code"):
        org.invite_code = _make_invite_code()

    db.commit()
    db.refresh(org)
    return _serialize_org(db, org, membership.role)


@router.delete("/{org_id}", status_code=204)
def delete_organization(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org, _ = require_org_admin(db, org_id, current_user.id)
    db.delete(org)
    db.commit()
    return Response(status_code=204)


# --------------------------------------------------
# 22B: Admin & employee roles / member management
# --------------------------------------------------

@router.get("/{org_id}/members", response_model=list[OrgMemberResponse])
def list_org_members(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_org_member(db, org_id, current_user.id)

    rows = (
        db.query(OrganizationMember, User)
        .join(User, User.id == OrganizationMember.user_id)
        .filter(OrganizationMember.organization_id == org_id)
        .order_by(OrganizationMember.role.asc(), User.name.asc())
        .all()
    )
    ticket_counts = dict(
        db.query(Ticket.user_id, func.count(Ticket.id))
        .filter(Ticket.organization_id == org_id)
        .group_by(Ticket.user_id)
        .all()
    )
    return [
        OrgMemberResponse(
            id=member.id,
            user_id=user.id,
            name=user.name,
            email=user.email,
            role=member.role,
            joined_at=member.joined_at,
            ticket_count=int(ticket_counts.get(user.id, 0)),
        )
        for member, user in rows
    ]


@router.post("/{org_id}/members", response_model=OrgMemberResponse, status_code=201)
def add_org_member(
    org_id: int,
    data: OrgMemberAddRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_org_admin(db, org_id, current_user.id)

    target_email = str(data.email).strip().lower()
    user = db.query(User).filter(User.email == target_email).first()
    if not user:
        raise HTTPException(
            status_code=404,
            detail="No registered Resolve account found with that email. Ask them to sign up or share your invite code.",
        )

    existing = db.query(OrganizationMember).filter(
        OrganizationMember.organization_id == org_id,
        OrganizationMember.user_id == user.id,
    ).first()
    if existing:
        raise HTTPException(
            status_code=409,
            detail="This user is already a member of the organization.",
        )

    member = OrganizationMember(
        organization_id=org_id,
        user_id=user.id,
        role=data.role,
        invited_by=current_user.id,
    )
    db.add(member)
    db.commit()
    db.refresh(member)

    return OrgMemberResponse(
        id=member.id,
        user_id=user.id,
        name=user.name,
        email=user.email,
        role=member.role,
        joined_at=member.joined_at,
        ticket_count=0,
    )


@router.patch("/{org_id}/members/{member_id}", response_model=OrgMemberResponse)
def update_org_member_role(
    org_id: int,
    member_id: int,
    data: OrgMemberUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_org_admin(db, org_id, current_user.id)

    member = db.query(OrganizationMember).filter(
        OrganizationMember.id == member_id,
        OrganizationMember.organization_id == org_id,
    ).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found.")

    if member.role == "admin" and data.role != "admin":
        admin_count = (
            db.query(func.count(OrganizationMember.id))
            .filter(
                OrganizationMember.organization_id == org_id,
                OrganizationMember.role == "admin",
            )
            .scalar()
            or 0
        )
        if admin_count <= 1:
            raise HTTPException(
                status_code=400,
                detail="Cannot demote the last organization administrator.",
            )

    member.role = data.role
    db.commit()
    db.refresh(member)
    user = db.get(User, member.user_id)
    return OrgMemberResponse(
        id=member.id,
        user_id=user.id,
        name=user.name,
        email=user.email,
        role=member.role,
        joined_at=member.joined_at,
    )


@router.delete("/{org_id}/members/{member_id}", status_code=204)
def remove_org_member(
    org_id: int,
    member_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _, caller = require_org_member(db, org_id, current_user.id)

    member = db.query(OrganizationMember).filter(
        OrganizationMember.id == member_id,
        OrganizationMember.organization_id == org_id,
    ).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found.")

    if caller.role != "admin" and member.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Only administrators can remove other members.",
        )

    if member.role == "admin":
        admin_count = (
            db.query(func.count(OrganizationMember.id))
            .filter(
                OrganizationMember.organization_id == org_id,
                OrganizationMember.role == "admin",
            )
            .scalar()
            or 0
        )
        if admin_count <= 1:
            raise HTTPException(
                status_code=400,
                detail="Cannot remove the last administrator. Assign another admin or delete the organization.",
            )

    db.delete(member)
    db.commit()
    return Response(status_code=204)


# --------------------------------------------------
# 22C & 22D: Organization knowledge isolation + PDF/DOCX/CSV ingestion
# --------------------------------------------------

@router.get("/{org_id}/knowledge", response_model=list[OrgDocumentSummary])
def list_org_knowledge(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_org_member(db, org_id, current_user.id)

    entries = db.query(KnowledgeBase).filter(
        KnowledgeBase.organization_id == org_id,
        KnowledgeBase.visibility == "organization",
    ).order_by(KnowledgeBase.created_at.desc(), KnowledgeBase.id.desc()).all()

    grouped: dict[str, OrgDocumentSummary] = {}
    for e in entries:
        doc_key = e.document_id or f"entry:{e.id}"
        if doc_key not in grouped:
            grouped[doc_key] = OrgDocumentSummary(
                document_id=doc_key,
                document_name=e.document_name or e.title,
                source_type=e.source_type,
                source_url=e.source_url,
                chunk_count=1,
                labels=list(e.labels or []),
                preview=(e.solution or e.description or "")[:220],
                created_at=e.created_at,
            )
        else:
            grouped[doc_key].chunk_count += 1

    return list(grouped.values())


@router.post("/{org_id}/knowledge/upload", status_code=201)
async def upload_org_document(
    org_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_org_admin(db, org_id, current_user.id)

    raw_bytes = await file.read()
    try:
        result = ingest_uploaded_file(
            db,
            organization_id=org_id,
            owner_id=current_user.id,
            filename=file.filename or "document.txt",
            data=raw_bytes,
            labels=["Uploaded"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return result


@router.post("/{org_id}/knowledge/manual", status_code=201)
def add_manual_org_solution(
    org_id: int,
    data: ManualOrgKnowledgeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_org_admin(db, org_id, current_user.id)

    result = ingest_chunks(
        db,
        organization_id=org_id,
        owner_id=current_user.id,
        document_name=data.title,
        source_type="org_verified",
        chunks=[
            {
                "title": data.title,
                "description": data.problem or data.title,
                "solution": data.solution,
            }
        ],
        labels=(data.labels or []) + ["Verified"],
    )
    return result


@router.delete("/{org_id}/knowledge/document/{document_id:path}", status_code=204)
def delete_org_document(
    org_id: int,
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_org_admin(db, org_id, current_user.id)

    if document_id.startswith("entry:"):
        try:
            entry_id = int(document_id.split(":", 1)[1])
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid document ID.")
        deleted = db.query(KnowledgeBase).filter(
            KnowledgeBase.id == entry_id,
            KnowledgeBase.organization_id == org_id,
        ).delete(synchronize_session=False)
    else:
        deleted = db.query(KnowledgeBase).filter(
            KnowledgeBase.organization_id == org_id,
            KnowledgeBase.document_id == document_id,
        ).delete(synchronize_session=False)

    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found.")

    db.commit()
    return Response(status_code=204)


# --------------------------------------------------
# 22E & 22F: Google Drive, GitHub, and Jira integrations
# --------------------------------------------------

@router.get("/{org_id}/integrations", response_model=list[IntegrationResponse])
def list_org_integrations(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_org_admin(db, org_id, current_user.id)

    rows = db.query(OrgIntegration).filter(
        OrgIntegration.organization_id == org_id
    ).all()
    by_provider = {row.provider: row for row in rows}
    return [_serialize_integration(p, by_provider.get(p)) for p in SUPPORTED_PROVIDERS]


@router.put("/{org_id}/integrations/{provider}", response_model=IntegrationResponse)
def upsert_org_integration(
    org_id: int,
    provider: str,
    data: IntegrationUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if provider not in SUPPORTED_PROVIDERS:
        raise HTTPException(status_code=404, detail="Unsupported integration provider.")
    require_org_admin(db, org_id, current_user.id)

    row = db.query(OrgIntegration).filter(
        OrgIntegration.organization_id == org_id,
        OrgIntegration.provider == provider,
    ).first()

    # Keep only non-empty credential strings so leaving an input blank won't wipe saved tokens
    clean_creds = None
    if data.credentials is not None:
        clean_creds = {
            k: str(v).strip()
            for k, v in data.credentials.items()
            if v is not None and str(v).strip()
        }

    if not row:
        row = OrgIntegration(
            organization_id=org_id,
            provider=provider,
            enabled=data.enabled,
            config=data.config or {},
            credentials_encrypted=encrypt_secret_dict(clean_creds),
        )
        db.add(row)
    else:
        row.enabled = data.enabled
        row.config = data.config or {}
        if clean_creds:
            row.credentials_encrypted = encrypt_secret_dict(clean_creds)

    db.commit()
    db.refresh(row)
    return _serialize_integration(provider, row)


@router.delete("/{org_id}/integrations/{provider}", status_code=204)
def delete_org_integration(
    org_id: int,
    provider: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if provider not in SUPPORTED_PROVIDERS:
        raise HTTPException(status_code=404, detail="Unsupported integration provider.")
    require_org_admin(db, org_id, current_user.id)

    row = db.query(OrgIntegration).filter(
        OrgIntegration.organization_id == org_id,
        OrgIntegration.provider == provider,
    ).first()
    if row:
        db.delete(row)
        db.commit()
    return Response(status_code=204)


@router.post("/{org_id}/integrations/{provider}/sync")
def trigger_integration_sync(
    org_id: int,
    provider: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if provider not in SUPPORTED_PROVIDERS:
        raise HTTPException(status_code=404, detail="Unsupported integration provider.")
    require_org_admin(db, org_id, current_user.id)

    row = db.query(OrgIntegration).filter(
        OrgIntegration.organization_id == org_id,
        OrgIntegration.provider == provider,
    ).first()
    if not row:
        raise HTTPException(
            status_code=400,
            detail=f"Configure {provider.replace('_', ' ').title()} before syncing.",
        )

    outcome = run_integration_sync(db, row, owner_id=current_user.id)
    return {
        **outcome,
        "integration": _serialize_integration(provider, row).model_dump(mode="json"),
    }


# --------------------------------------------------
# 22G: Unresolved ticket escalation
# --------------------------------------------------

@router.post(
    "/{org_id}/tickets/{ticket_id}/escalate",
    response_model=EscalationResponse,
    status_code=201,
)
def escalate_org_ticket(
    org_id: int,
    ticket_id: int,
    data: EscalationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_org_member(db, org_id, current_user.id)

    ticket = db.query(Ticket).filter(
        Ticket.id == ticket_id,
        Ticket.organization_id == org_id,
        Ticket.user_id == current_user.id,
    ).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Conversation not found in this organization.")

    existing = db.query(TicketEscalation).filter(
        TicketEscalation.ticket_id == ticket_id
    ).first()
    if existing:
        raise HTTPException(
            status_code=409,
            detail="This conversation has already been escalated.",
        )

    esc = TicketEscalation(
        organization_id=org_id,
        ticket_id=ticket_id,
        requested_by=current_user.id,
        priority=data.priority,
        status="open",
        reason=data.reason,
    )
    ticket.is_escalated = True
    ticket.status = "escalated"

    db.add(esc)
    db.commit()
    db.refresh(esc)
    return _serialize_escalation(db, esc)


@router.get("/{org_id}/escalations", response_model=list[EscalationResponse])
def list_org_escalations(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _, membership = require_org_member(db, org_id, current_user.id)

    query = db.query(TicketEscalation).filter(
        TicketEscalation.organization_id == org_id
    )
    if membership.role != "admin":
        query = query.filter(TicketEscalation.requested_by == current_user.id)

    rows = query.order_by(
        TicketEscalation.created_at.desc(),
        TicketEscalation.id.desc(),
    ).all()
    return [_serialize_escalation(db, esc) for esc in rows]


@router.patch("/{org_id}/escalations/{esc_id}", response_model=EscalationResponse)
def update_org_escalation(
    org_id: int,
    esc_id: int,
    data: EscalationUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    kb_service: KnowledgeBaseService = Depends(get_kb_service),
):
    require_org_admin(db, org_id, current_user.id)

    esc = db.query(TicketEscalation).filter(
        TicketEscalation.id == esc_id,
        TicketEscalation.organization_id == org_id,
    ).first()
    if not esc:
        raise HTTPException(status_code=404, detail="Escalation not found.")

    updates = data.model_dump(exclude_unset=True)
    if "priority" in updates and updates["priority"]:
        esc.priority = updates["priority"]
    if "assigned_to" in updates:
        if updates["assigned_to"] is not None:
            valid_member = db.query(OrganizationMember).filter(
                OrganizationMember.organization_id == org_id,
                OrganizationMember.user_id == updates["assigned_to"],
            ).first()
            if not valid_member:
                raise HTTPException(status_code=400, detail="Assignee must be a member of this organization.")
        esc.assigned_to = updates["assigned_to"]
    if "resolution_notes" in updates:
        esc.resolution_notes = updates["resolution_notes"]
    if "save_resolution_to_kb" in updates and updates["save_resolution_to_kb"] is not None:
        esc.save_resolution_to_kb = updates["save_resolution_to_kb"]

    ticket = db.get(Ticket, esc.ticket_id)
    if "status" in updates and updates["status"]:
        esc.status = updates["status"]
        if ticket:
            ticket.status = updates["status"]
        if updates["status"] in ("resolved", "closed"):
            esc.resolved_at = datetime.now(timezone.utc)
        else:
            esc.resolved_at = None

    # Promote IT resolution to verified organization KB when resolved
    if (
        esc.status in ("resolved", "closed")
        and esc.save_resolution_to_kb
        and (esc.resolution_notes or "").strip()
        and ticket
    ):
        kb_service.save_verified_solution(
            db,
            ticket=ticket,
            followup=None,
            user_id=current_user.id,
            solution_text=esc.resolution_notes.strip(),
            organization_id=org_id,
        )
        ticket.is_verified = True

    db.commit()
    db.refresh(esc)
    return _serialize_escalation(db, esc)


# --------------------------------------------------
# 22H: Admin dashboard & support analytics
# --------------------------------------------------

@router.get("/{org_id}/analytics")
def get_org_analytics(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_org_admin(db, org_id, current_user.id)
    return build_org_analytics(db, org_id)
