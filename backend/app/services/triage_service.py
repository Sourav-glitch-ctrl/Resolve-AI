import re

from backend.app.database.session import SessionLocal
from backend.app.repositories.ticket_repository import TicketRepository
from backend.app.services.attachment_service import save_attachments
from backend.app.services.duplicate_service import DuplicateDetector
from backend.app.services.evidence_service import EvidenceExtractor
from backend.app.services.reply_service import ReplyGenerator
from backend.app.services.routing_service import TicketRouter
from backend.app.services.vector_retrieval_service import VectorRetriever


VERIFIED_KB_THRESHOLD = 0.72
ORG_KB_THRESHOLD = 0.48

_DOC_META_PATTERN = re.compile(
    r"\b(pdf|docx?|csv|file|files|document|documents|uploaded|upload|resume|cv|"
    r"handbook|policy|policies|manual|report|sheet|spreadsheet|summarize|summary|"
    r"overview|knowledge\s*base|org\s*kb)\b",
    re.IGNORECASE,
)


def is_document_meta_query(query: str) -> bool:
    return bool(_DOC_META_PATTERN.search(query or ""))


def mentioned_source_types(query: str) -> list[str] | None:
    lower = (query or "").lower()
    types = []
    if "pdf" in lower:
        types.append("pdf")
    if "docx" in lower or "word doc" in lower:
        types.append("docx")
    if "csv" in lower or "spreadsheet" in lower or "sheet" in lower:
        types.append("csv")
    if "drive" in lower:
        types.append("google_drive")
    if "jira" in lower:
        types.append("jira")
    if "github" in lower:
        types.append("github_org")
    return types or None


class TriageService:

    def __init__(self):

        self.retriever = VectorRetriever()
        self.detector = DuplicateDetector()
        self.router = TicketRouter()
        self.extractor = EvidenceExtractor()
        self.generator = ReplyGenerator()
        self.repository = TicketRepository()

    def _select_verified_matches(self, results, source_types=("verified_solution", "org_verified")):
        return [
            item for item in results
            if item.get("source_type") in source_types
            and item.get("similarity_score", 0) >= VERIFIED_KB_THRESHOLD
        ]

    def _prepare(self, query, user_id, organization_id=None):
        # Semantic retrieval (strictly isolated by organization_id!)
        results = self.retriever.search(
            query,
            top_k=4 if organization_id is not None else 3,
            user_id=user_id,
            organization_id=organization_id,
        )

        # Duplicate detection
        duplicate = self.detector.detect(results)

        # Ticket classification
        routing = self.router.route(query)

        if organization_id is not None:
            verified_matches = self._select_verified_matches(
                results, source_types=("org_verified",)
            )
            org_matches = [
                item for item in results
                if item.get("similarity_score", 0) >= ORG_KB_THRESHOLD
            ]

            # For broad queries referencing uploaded docs/PDFs/resumes, always pull recent matching org chunks
            if is_document_meta_query(query):
                preferred_types = mentioned_source_types(query)
                recent_chunks = self.retriever.list_recent_org_chunks(
                    organization_id, limit=6, source_types=preferred_types
                )
                if not recent_chunks and preferred_types:
                    recent_chunks = self.retriever.list_recent_org_chunks(
                        organization_id, limit=6
                    )
                seen_ids = {r.get("kb_id") for r in org_matches}
                for chunk in recent_chunks:
                    if chunk.get("kb_id") not in seen_ids:
                        org_matches.append(chunk)
                        seen_ids.add(chunk.get("kb_id"))
                org_matches = org_matches[:6]

            if verified_matches:
                ordered = verified_matches + [
                    r for r in org_matches if r not in verified_matches
                ]
                evidence = self.extractor.extract(ordered)
                response_source = "verified_kb"
            elif org_matches:
                evidence = self.extractor.extract(org_matches)
                response_source = "org_kb"
            else:
                evidence = []
                response_source = "llm_fallback"
        else:
            verified_matches = self._select_verified_matches(
                results, source_types=("verified_solution",)
            )
            if verified_matches:
                ordered = verified_matches + [
                    r for r in results if r not in verified_matches
                ]
                evidence = self.extractor.extract(ordered)
                response_source = "verified_kb"
            elif duplicate["is_potential_duplicate"]:
                evidence = self.extractor.extract(results)
                response_source = "rag"
            else:
                evidence = []
                response_source = "llm_fallback"

        return results, duplicate, routing, evidence, response_source

    def _persist_ticket_and_attachments(self, user_id, result, images):
        ticket_id = self.repository.save_ticket(user_id, result)
        if images:
            with SessionLocal() as db:
                save_attachments(
                    db,
                    ticket_id=ticket_id,
                    followup_id=None,
                    user_id=user_id,
                    attachments=images,
                )
                db.commit()
        return ticket_id

    def process(
        self,
        query,
        user_id,
        response_style="balanced",
        images=None,
        organization_id=None,
    ):
        images = images or []
        results, duplicate, routing, evidence, response_source = (
            self._prepare(query, user_id, organization_id=organization_id)
        )

        if response_source in ("verified_kb", "org_kb", "rag"):
            reply = self.generator.generate_rag_response(
                query,
                evidence,
                response_style=response_style,
                images=images,
            )
        else:
            reply = self.generator.generate_fallback_response(
                query,
                response_style=response_style,
                images=images,
            )

        result = {
            "organization_id": organization_id,
            "query": query,
            "duplicate_detection": duplicate,
            "routing": routing,
            "similar_issues": results,
            "evidence": evidence,
            "suggested_response": reply,
            "response_source": response_source,
            "status": "open",
            "is_verified": False
        }

        ticket_id = self._persist_ticket_and_attachments(user_id, result, images)
        result["ticket_id"] = ticket_id

        return result

    def stream_process(
        self,
        query,
        user_id,
        response_style="balanced",
        images=None,
        organization_id=None,
    ):
        images = images or []
        yield ("meta", {"phase": "searching"})

        results, duplicate, routing, evidence, response_source = (
            self._prepare(query, user_id, organization_id=organization_id)
        )

        yield ("meta", {
            "phase": "generating",
            "response_source": response_source,
            "category": routing["category"],
        })

        chunks = []
        stream = (
            self.generator.stream_rag_response(
                query,
                evidence,
                response_style=response_style,
                images=images,
            )
            if response_source in ("verified_kb", "org_kb", "rag")
            else self.generator.stream_fallback_response(
                query,
                response_style=response_style,
                images=images,
            )
        )

        for text in stream:
            chunks.append(text)
            yield ("token", text)

        reply = "".join(chunks).strip()
        if not reply:
            raise RuntimeError("Empty AI response.")

        result = {
            "organization_id": organization_id,
            "query": query,
            "duplicate_detection": duplicate,
            "routing": routing,
            "similar_issues": results,
            "evidence": evidence,
            "suggested_response": reply,
            "response_source": response_source,
            "status": "open",
            "is_verified": False
        }

        ticket_id = self._persist_ticket_and_attachments(user_id, result, images)
        result["ticket_id"] = ticket_id

        yield ("done", result)
