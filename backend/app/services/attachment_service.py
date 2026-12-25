import base64
import binascii
import re
from pathlib import Path

from sqlalchemy.orm import Session

from backend.app.models.attachment import TicketAttachment


ALLOWED_MIME_TYPES = {
    "image/png",
    "image/jpeg",
    "image/webp",
    "image/gif",
}
MAX_IMAGES_PER_MESSAGE = 4
MAX_IMAGE_BYTES = 4 * 1024 * 1024  # 4 MB per image


def _sanitize_filename(name: str, mime_type: str) -> str:
    ext_map = {
        "image/png": ".png",
        "image/jpeg": ".jpg",
        "image/webp": ".webp",
        "image/gif": ".gif",
    }
    base = Path(name or "").name
    base = re.sub(r"[^\w.\- ]+", "_", base).strip()
    if not base:
        base = "screenshot" + ext_map.get(mime_type, ".png")
    return base[:120]


def _matches_magic_bytes(data: bytes, mime_type: str) -> bool:
    if mime_type == "image/png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if mime_type == "image/jpeg":
        return data.startswith(b"\xff\xd8\xff")
    if mime_type == "image/gif":
        return data.startswith(b"GIF87a") or data.startswith(b"GIF89a")
    if mime_type == "image/webp":
        return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    return False


def validate_and_decode_attachments(raw_images) -> list[dict]:
    if not raw_images:
        return []

    if len(raw_images) > MAX_IMAGES_PER_MESSAGE:
        raise ValueError(
            f"You can attach up to {MAX_IMAGES_PER_MESSAGE} images per message."
        )

    decoded_items = []
    for item in raw_images:
        mime_type = item.mime_type.lower().strip()
        if mime_type not in ALLOWED_MIME_TYPES:
            raise ValueError(
                "Unsupported image format. Please use PNG, JPEG, WebP, or GIF."
            )

        raw_b64 = (item.data_base64 or "").strip()
        if raw_b64.startswith("data:"):
            parts = raw_b64.split(",", 1)
            if len(parts) != 2:
                raise ValueError("Invalid image data.")
            raw_b64 = parts[1].strip()

        if len(raw_b64) > (MAX_IMAGE_BYTES * 2):
            raise ValueError("Each image must be 4 MB or smaller.")

        try:
            binary = base64.b64decode(raw_b64, validate=True)
        except (binascii.Error, ValueError):
            raise ValueError("Invalid base64 image encoding.")

        if not binary:
            raise ValueError("Attached image is empty.")

        if len(binary) > MAX_IMAGE_BYTES:
            raise ValueError("Each image must be 4 MB or smaller.")

        if not _matches_magic_bytes(binary, mime_type):
            raise ValueError(
                "File content does not match the declared image format."
            )

        canonical_b64 = base64.b64encode(binary).decode("ascii")
        filename = _sanitize_filename(item.filename, mime_type)

        decoded_items.append({
            "filename": filename,
            "mime_type": mime_type,
            "size_bytes": len(binary),
            "data": binary,
            "data_url": f"data:{mime_type};base64,{canonical_b64}",
        })

    return decoded_items


def to_langchain_image_blocks(attachments: list[dict]) -> list[dict]:
    return [
        {
            "type": "image_url",
            "image_url": {"url": att["data_url"]},
        }
        for att in attachments
        if att.get("data_url")
    ]


def save_attachments(
    db: Session,
    *,
    ticket_id: int,
    followup_id: int | None,
    user_id: int,
    attachments: list[dict],
) -> list[TicketAttachment]:
    rows = []
    for att in attachments:
        row = TicketAttachment(
            ticket_id=ticket_id,
            followup_id=followup_id,
            user_id=user_id,
            filename=att["filename"],
            mime_type=att["mime_type"],
            size_bytes=att["size_bytes"],
            data=att["data"],
        )
        db.add(row)
        rows.append(row)
    if rows:
        db.flush()
    return rows


def serialize_attachment(row: TicketAttachment) -> dict:
    b64 = base64.b64encode(bytes(row.data)).decode("ascii")
    return {
        "id": row.id,
        "filename": row.filename,
        "mime_type": row.mime_type,
        "size_bytes": row.size_bytes,
        "data_url": f"data:{row.mime_type};base64,{b64}",
    }
