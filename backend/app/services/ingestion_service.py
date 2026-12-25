import csv
import io
import re
import uuid
import xml.etree.ElementTree as ET
import zipfile
import zlib
from pathlib import Path

from sqlalchemy.orm import Session

from backend.app.models.knowledge_base import KnowledgeBase
from backend.app.rag.embeddings import MODEL_NAME, get_embedding_model


MAX_DOC_BYTES = 10 * 1024 * 1024  # 10 MB per document
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".csv", ".txt", ".md"}
MAX_CHUNKS_PER_DOC = 80
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150


def _clean_whitespace(text: str) -> str:
    text = text.replace("\x00", " ").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _looks_readable(text: str) -> bool:
    """Reject empty or binary/escaped garbage like '\\030' from malformed PDF extraction."""
    if not text:
        return False
    # Strip raw backslash-octal escapes (e.g. \030) before checking real content
    without_escapes = re.sub(r"\\[0-7]{3}", " ", text)
    alnum_count = sum(1 for ch in without_escapes if ch.isalnum())
    if alnum_count < 8:
        return False
    words = re.findall(r"[A-Za-z0-9]{2,}", without_escapes)
    return len(words) >= 2


def _extract_pdf_fallback(data: bytes) -> str:
    """Pure-Python PDF text extractor fallback for uncompressed or FlateDecode streams."""
    extracted_parts: list[str] = []

    def _decode_pdf_literal(raw: bytes) -> str:
        raw = (
            raw.replace(b"\\n", b"\n")
            .replace(b"\\r", b"\r")
            .replace(b"\\t", b"\t")
            .replace(b"\\(", b"(")
            .replace(b"\\)", b")")
            .replace(b"\\\\", b"\\")
        )
        return raw.decode("latin-1", errors="ignore")

    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, re.DOTALL):
        stream = match.group(1)
        candidates = [stream]
        try:
            candidates.insert(0, zlib.decompress(stream))
        except zlib.error:
            pass

        for content in candidates:
            if b"BT" not in content and b"Tj" not in content and b"TJ" not in content:
                continue
            for tj in re.finditer(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)\s*Tj", content):
                extracted_parts.append(_decode_pdf_literal(tj.group(1)))
            for tj_arr in re.finditer(rb"\[(.*?)\]\s*TJ", content, re.DOTALL):
                inner = tj_arr.group(1)
                pieces = [
                    _decode_pdf_literal(s.group(1))
                    for s in re.finditer(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)", inner)
                ]
                if pieces:
                    extracted_parts.append("".join(pieces))
            break

    return _clean_whitespace("\n".join(extracted_parts))


def extract_pdf_text(data: bytes) -> str:
    pypdf_available = False
    try:
        from pypdf import PdfReader

        pypdf_available = True
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            try:
                decrypted = reader.decrypt("")
            except Exception as exc:
                raise ValueError(
                    "This PDF is password-protected. Please upload an unlocked copy."
                ) from exc
            if not decrypted:
                raise ValueError(
                    "This PDF is password-protected. Please upload an unlocked copy."
                )

        pages = [page.extract_text() or "" for page in reader.pages]
        text = _clean_whitespace("\n\n".join(pages))
        if _looks_readable(text):
            return text
    except ImportError:
        pass
    except ValueError:
        raise
    except Exception:
        pass

    if not pypdf_available:
        fallback_text = _extract_pdf_fallback(data)
        if _looks_readable(fallback_text):
            return fallback_text

    raise ValueError(
        "Could not extract readable text from this PDF. Make sure it contains "
        "selectable text (not scanned images) and is not encrypted."
    )


def extract_docx_text(data: bytes) -> str:
    # Primary: python-docx (reads paragraphs and tables accurately)
    try:
        from docx import Document

        doc = Document(io.BytesIO(data))
        lines: list[str] = []
        for para in doc.paragraphs:
            txt = para.text.strip()
            if txt:
                lines.append(txt)
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip().replace("\n", " ") for c in row.cells]
                row_line = " | ".join(c for c in cells if c)
                if row_line:
                    lines.append(row_line)

        result = _clean_whitespace("\n".join(lines))
        if result:
            return result
    except ImportError:
        pass
    except Exception as exc:
        raise ValueError("Invalid or corrupted DOCX file.") from exc

    # Fallback: stdlib ZIP/XML parser
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if "word/document.xml" not in archive.namelist():
                raise ValueError("Invalid DOCX file (missing word/document.xml).")
            xml_bytes = archive.read("word/document.xml")
    except zipfile.BadZipFile as exc:
        raise ValueError("Invalid or corrupted DOCX file.") from exc

    root = ET.fromstring(xml_bytes)
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    lines = []

    for para in root.findall(".//w:p", ns):
        texts = [t.text for t in para.findall(".//w:t", ns) if t.text]
        line = "".join(texts).strip()
        if line:
            lines.append(line)

    result = _clean_whitespace("\n".join(lines))
    if not result:
        raise ValueError("No readable text found inside the DOCX file.")
    return result


def extract_csv_chunks(data: bytes, filename: str) -> list[dict]:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("latin-1", errors="ignore")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("CSV file has no header row.")

    chunks: list[dict] = []
    title_keys = ("title", "question", "problem", "issue", "subject", "summary")
    solution_keys = ("solution", "answer", "resolution", "fix", "steps", "response")

    for idx, row in enumerate(reader, start=1):
        if len(chunks) >= MAX_CHUNKS_PER_DOC:
            break
        cleaned_row = {
            (k or "").strip(): (v or "").strip()
            for k, v in row.items()
            if (k or "").strip() and (v or "").strip()
        }
        if not cleaned_row:
            continue

        lower_map = {k.lower(): v for k, v in cleaned_row.items()}
        title = next(
            (lower_map[k] for k in title_keys if k in lower_map),
            f"{filename} · Row {idx}",
        )
        solution = next(
            (lower_map[k] for k in solution_keys if k in lower_map),
            None,
        )
        body = "\n".join(f"{k}: {v}" for k, v in cleaned_row.items())
        chunks.append({
            "title": title[:200],
            "description": body[:3500],
            "solution": (solution or body)[:4000],
        })

    if not chunks:
        raise ValueError("CSV file did not contain any non-empty rows.")
    return chunks


def extract_plain_text(data: bytes) -> str:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("latin-1", errors="ignore")
    cleaned = _clean_whitespace(text)
    if not cleaned:
        raise ValueError("File contains no readable text.")
    return cleaned


def chunk_text(
    text: str,
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
    max_chunks: int = MAX_CHUNKS_PER_DOC,
) -> list[str]:
    text = _clean_whitespace(text)
    if not text:
        return []

    if len(text) <= chunk_size:
        return [text]

    chunks: list[str] = []
    start = 0
    step = max(1, chunk_size - overlap)
    while start < len(text) and len(chunks) < max_chunks:
        end = min(len(text), start + chunk_size)
        slice_text = text[start:end]
        if end < len(text):
            break_at = max(
                slice_text.rfind("\n\n"),
                slice_text.rfind(". "),
                slice_text.rfind("\n"),
            )
            if break_at > chunk_size // 2:
                end = start + break_at + 1
                slice_text = text[start:end]
        cleaned = slice_text.strip()
        if cleaned:
            chunks.append(cleaned)
        if end >= len(text):
            break
        start = max(end - overlap, start + step)

    return chunks


def detect_source_type(filename: str) -> str:
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(
            "Unsupported file type. Upload PDF, DOCX, CSV, TXT, or MD files."
        )
    return ext.lstrip(".")


def ingest_chunks(
    db: Session,
    *,
    organization_id: int,
    owner_id: int | None,
    document_name: str,
    source_type: str,
    chunks: list[dict],
    labels: list[str] | None = None,
    source_url: str | None = None,
    document_id: str | None = None,
) -> dict:
    if not chunks:
        raise ValueError("No content available to ingest.")

    doc_id = document_id or f"{source_type}:{uuid.uuid4().hex[:16]}"
    safe_labels = [lbl.strip() for lbl in (labels or []) if lbl and lbl.strip()][:10]
    if source_type.upper() not in safe_labels and source_type not in safe_labels:
        safe_labels.append(source_type)

    # Remove prior chunks for the same document_id (idempotent re-sync / re-upload)
    db.query(KnowledgeBase).filter(
        KnowledgeBase.organization_id == organization_id,
        KnowledgeBase.document_id == doc_id,
    ).delete(synchronize_session=False)

    embed_inputs = [
        f"{document_name} · {c['title']}\n\n{c['description']}"
        for c in chunks
    ]
    embeddings = get_embedding_model().embed_documents(embed_inputs)

    for chunk, vector in zip(chunks, embeddings):
        entry = KnowledgeBase(
            issue_number=None,
            ticket_id=None,
            owner_id=owner_id,
            organization_id=organization_id,
            document_id=doc_id,
            document_name=document_name[:255],
            title=chunk["title"][:240],
            description=chunk["description"][:4000],
            solution=(chunk.get("solution") or chunk["description"])[:4500],
            labels=safe_labels,
            source_url=source_url,
            source_type=source_type,
            visibility="organization",
            embedding=vector.tolist(),
            embedding_model=MODEL_NAME,
        )
        db.add(entry)

    db.commit()
    return {
        "document_id": doc_id,
        "document_name": document_name[:255],
        "source_type": source_type,
        "chunk_count": len(chunks),
    }


def ingest_uploaded_file(
    db: Session,
    *,
    organization_id: int,
    owner_id: int,
    filename: str,
    data: bytes,
    source_type_override: str | None = None,
    source_url: str | None = None,
    document_id: str | None = None,
    labels: list[str] | None = None,
) -> dict:
    if not data:
        raise ValueError("Uploaded file is empty.")
    if len(data) > MAX_DOC_BYTES:
        raise ValueError("File exceeds the 10 MB size limit.")

    safe_name = Path(filename or "document.txt").name[:255]
    file_kind = detect_source_type(safe_name)
    source_type = source_type_override or file_kind

    if file_kind == "csv":
        chunks = extract_csv_chunks(data, safe_name)
    else:
        if file_kind == "pdf":
            full_text = extract_pdf_text(data)
        elif file_kind == "docx":
            full_text = extract_docx_text(data)
        else:
            full_text = extract_plain_text(data)

        raw_chunks = chunk_text(full_text)
        chunks = [
            {
                "title": (
                    f"{safe_name} (Part {idx}/{len(raw_chunks)})"
                    if len(raw_chunks) > 1
                    else safe_name
                ),
                "description": body,
                "solution": body,
            }
            for idx, body in enumerate(raw_chunks, start=1)
        ]

    return ingest_chunks(
        db,
        organization_id=organization_id,
        owner_id=owner_id,
        document_name=safe_name,
        source_type=source_type,
        chunks=chunks,
        labels=labels,
        source_url=source_url,
        document_id=document_id,
    )
