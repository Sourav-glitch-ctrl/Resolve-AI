from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


ImageMimeType = Literal["image/png", "image/jpeg", "image/webp", "image/gif"]

DEFAULT_IMAGE_TICKET_QUERY = (
    "Please inspect the attached screenshot(s) and help me resolve the issue."
)
DEFAULT_IMAGE_FOLLOWUP_QUERY = (
    "Please inspect the attached screenshot(s) and continue helping with this issue."
)


class ImageAttachmentInput(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    filename: str = Field(default="screenshot.png", max_length=120)
    mime_type: ImageMimeType
    data_base64: str = Field(min_length=1)


class AttachmentResponse(BaseModel):

    id: int
    filename: str
    mime_type: ImageMimeType
    size_bytes: int
    data_url: str


class TicketCreate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    query: str = Field(default="", max_length=5000)
    organization_id: int | None = None
    images: list[ImageAttachmentInput] = Field(
        default_factory=list,
        max_length=4
    )

    @model_validator(mode="after")
    def validate_query_or_images(self):
        cleaned = (self.query or "").strip()
        if not self.images and len(cleaned) < 5:
            raise ValueError("Enter at least 5 characters or attach an image.")
        self.query = cleaned or DEFAULT_IMAGE_TICKET_QUERY
        return self


class TicketUpdate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    title: str | None = Field(
        default=None,
        min_length=1,
        max_length=120
    )
    is_pinned: bool | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("Title cannot be empty.")
        return value


class TicketResponse(BaseModel):

    id: int
    user_id: int
    organization_id: int | None = None
    query: str
    title: str | None = None
    ai_response: str | None
    category: str | None
    assigned_team: str | None
    similarity_score: float | None
    is_potential_duplicate: bool
    response_source: str | None
    status: str
    is_verified: bool
    is_pinned: bool = False
    is_escalated: bool = False
    created_at: datetime
    updated_at: datetime | None = None

    model_config = ConfigDict(
        from_attributes=True
    )


class FollowUpRequest(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    query: str = Field(default="", max_length=5000)
    organization_id: int | None = None
    images: list[ImageAttachmentInput] = Field(
        default_factory=list,
        max_length=4
    )

    @model_validator(mode="after")
    def validate_query_or_images(self):
        cleaned = (self.query or "").strip()
        if not self.images and len(cleaned) < 1:
            raise ValueError("Enter a message or attach an image.")
        self.query = cleaned or DEFAULT_IMAGE_FOLLOWUP_QUERY
        return self


class FollowUpResponse(BaseModel):

    id: int
    ticket_id: int
    query: str
    ai_response: str
    created_at: datetime
    attachments: list[AttachmentResponse] = Field(default_factory=list)


class FeedbackRequest(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    decision: Literal["helpful", "not_helpful"]
    followup_id: int | None = None
    corrected_response: str | None = Field(
        default=None,
        max_length=5000
    )
    comments: str | None = Field(
        default=None,
        max_length=2000
    )
    save_to_kb: bool | None = None


class FeedbackSummary(BaseModel):

    id: int
    ticket_id: int
    followup_id: int | None = None
    decision: Literal["helpful", "not_helpful"]
    corrected_response: str | None = None
    comments: str | None = None
    saved_to_kb: bool = False
    kb_entry_id: int | None = None
    updated_at: datetime | None = None

    model_config = ConfigDict(
        from_attributes=True
    )


class ConversationMessage(BaseModel):

    role: str
    content: str
    message_type: Literal["ticket", "followup"] = "ticket"
    followup_id: int | None = None
    response_source: str | None = None
    is_verified: bool = False
    feedback: FeedbackSummary | None = None
    attachments: list[AttachmentResponse] = Field(default_factory=list)


class KnowledgeEntryResponse(BaseModel):

    id: int
    ticket_id: int | None = None
    title: str
    description: str | None = None
    solution: str | None = None
    labels: list[str] | None = None
    source_type: str
    visibility: str
    created_at: datetime | None = None

    model_config = ConfigDict(
        from_attributes=True
    )
