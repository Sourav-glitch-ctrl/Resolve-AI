from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


OrgRole = Literal["admin", "employee"]
IntegrationProvider = Literal["google_drive", "github", "jira"]
EscalationPriority = Literal["low", "medium", "high", "critical"]
EscalationStatus = Literal["open", "in_progress", "resolved", "closed"]


class OrganizationCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    it_support_email: EmailStr | None = None

    @field_validator("name")
    @classmethod
    def check_name(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Organization name cannot be empty.")
        return value


class OrganizationUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    it_support_email: EmailStr | None = None
    regenerate_invite_code: bool = False


class OrganizationJoinRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    invite_code: str = Field(min_length=4, max_length=32)


class OrganizationResponse(BaseModel):
    id: int
    name: str
    slug: str
    description: str | None = None
    it_support_email: str | None = None
    invite_code: str | None = None
    role: OrgRole
    member_count: int = 0
    kb_document_count: int = 0
    open_escalations: int = 0
    created_at: datetime | None = None


class OrgMemberAddRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    email: EmailStr
    role: OrgRole = "employee"


class OrgMemberUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: OrgRole


class OrgMemberResponse(BaseModel):
    id: int
    user_id: int
    name: str
    email: str
    role: OrgRole
    joined_at: datetime | None = None
    ticket_count: int = 0


class ManualOrgKnowledgeRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str = Field(min_length=3, max_length=200)
    problem: str = Field(default="", max_length=4000)
    solution: str = Field(min_length=5, max_length=10000)
    labels: list[str] = Field(default_factory=list, max_length=10)


class OrgDocumentSummary(BaseModel):
    document_id: str
    document_name: str
    source_type: str
    source_url: str | None = None
    chunk_count: int
    labels: list[str] = Field(default_factory=list)
    preview: str = ""
    created_at: datetime | None = None


class IntegrationUpdateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    enabled: bool = True
    config: dict = Field(default_factory=dict)
    # Only provided when setting/rotating secrets; omitted leaves stored secrets intact
    credentials: dict | None = None


class IntegrationResponse(BaseModel):
    provider: IntegrationProvider
    enabled: bool
    configured: bool
    has_credentials: bool
    config: dict = Field(default_factory=dict)
    last_synced_at: datetime | None = None
    last_sync_status: str | None = None
    last_sync_message: str | None = None
    last_synced_count: int = 0


class EscalationCreateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    priority: EscalationPriority = "medium"
    reason: str = Field(min_length=5, max_length=2000)


class EscalationUpdateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    status: EscalationStatus | None = None
    priority: EscalationPriority | None = None
    assigned_to: int | None = None
    resolution_notes: str | None = Field(default=None, max_length=5000)
    save_resolution_to_kb: bool | None = None


class EscalationResponse(BaseModel):
    id: int
    organization_id: int
    ticket_id: int
    ticket_title: str
    ticket_query: str
    ticket_ai_response: str | None = None
    requested_by: int
    requested_by_name: str
    requested_by_email: str
    assigned_to: int | None = None
    assigned_to_name: str | None = None
    priority: EscalationPriority
    status: EscalationStatus
    reason: str
    resolution_notes: str | None = None
    save_resolution_to_kb: bool = True
    created_at: datetime | None = None
    updated_at: datetime | None = None
    resolved_at: datetime | None = None
