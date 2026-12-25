from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from backend.app.models.followup import FollowUp
from backend.app.models.knowledge_base import KnowledgeBase
from backend.app.models.ticket import Ticket
from backend.app.rag.embeddings import MODEL_NAME, get_embedding_model


class KnowledgeBaseService:

    SOURCE_TYPE = "verified_solution"
    ORG_SOURCE_TYPE = "org_verified"

    @staticmethod
    def followup_source_key(ticket_id: int, followup_id: int) -> str:
        return f"ticket:{ticket_id}:followup:{followup_id}"

    def _source_type_for(self, organization_id: int | None) -> str:
        return self.ORG_SOURCE_TYPE if organization_id is not None else self.SOURCE_TYPE

    def _find_entry(
        self,
        db: Session,
        *,
        ticket_id: int,
        followup_id: int | None,
        user_id: int,
        organization_id: int | None = None,
    ) -> KnowledgeBase | None:
        source_type = self._source_type_for(organization_id)
        base = db.query(KnowledgeBase).filter(
            KnowledgeBase.source_type == source_type
        )
        if organization_id is not None:
            base = base.filter(KnowledgeBase.organization_id == organization_id)
        else:
            base = base.filter(
                KnowledgeBase.organization_id.is_(None),
                KnowledgeBase.owner_id == user_id,
            )

        if followup_id is None:
            return base.filter(KnowledgeBase.ticket_id == ticket_id).first()

        source_key = self.followup_source_key(ticket_id, followup_id)
        return base.filter(KnowledgeBase.source_url == source_key).first()

    def get_entry_for_target(
        self,
        db: Session,
        *,
        ticket_id: int,
        followup_id: int | None,
        user_id: int,
        organization_id: int | None = None,
    ) -> KnowledgeBase | None:
        return self._find_entry(
            db,
            ticket_id=ticket_id,
            followup_id=followup_id,
            user_id=user_id,
            organization_id=organization_id,
        )

    def save_verified_solution(
        self,
        db: Session,
        *,
        ticket: Ticket,
        followup: FollowUp | None,
        user_id: int,
        solution_text: str,
        organization_id: int | None = None,
    ) -> KnowledgeBase:
        problem = (followup.query if followup else ticket.query).strip()
        solution = solution_text.strip()

        if not problem or not solution:
            raise ValueError("Problem and solution text are required.")

        embed_text = f"{problem}\n\nVerified solution:\n{solution[:2500]}"
        embedding = get_embedding_model().embed_documents([embed_text])[0]

        followup_id = followup.id if followup else None
        org_id = organization_id if organization_id is not None else ticket.organization_id
        source_type = self._source_type_for(org_id)
        visibility = "organization" if org_id is not None else "private"

        existing = self._find_entry(
            db,
            ticket_id=ticket.id,
            followup_id=followup_id,
            user_id=user_id,
            organization_id=org_id,
        )

        title = (
            problem[:160]
            if followup
            else (ticket.title or problem)[:160]
        )
        labels = [ticket.category] if ticket.category else ["Verified"]
        if "Verified" not in labels:
            labels.append("Verified")

        doc_id = (
            f"org_verified:{ticket.id}:{followup_id or 'root'}"
            if org_id is not None
            else None
        )

        if existing:
            existing.title = title
            existing.description = problem
            existing.solution = solution
            existing.labels = labels
            existing.embedding = embedding.tolist()
            existing.embedding_model = MODEL_NAME
            existing.document_name = title
            db.flush()
            return existing

        entry = KnowledgeBase(
            issue_number=None,
            ticket_id=None if followup else ticket.id,
            owner_id=user_id,
            organization_id=org_id,
            document_id=doc_id,
            document_name=title if org_id is not None else None,
            title=title,
            description=problem,
            solution=solution,
            labels=labels,
            source_url=(
                self.followup_source_key(ticket.id, followup.id)
                if followup
                else f"ticket:{ticket.id}"
            ),
            source_type=source_type,
            visibility=visibility,
            embedding=embedding.tolist(),
            embedding_model=MODEL_NAME,
        )
        db.add(entry)
        db.flush()
        return entry

    def remove_verified_solution(
        self,
        db: Session,
        *,
        ticket_id: int,
        followup_id: int | None,
        user_id: int,
        organization_id: int | None = None,
    ) -> bool:
        entry = self._find_entry(
            db,
            ticket_id=ticket_id,
            followup_id=followup_id,
            user_id=user_id,
            organization_id=organization_id,
        )
        if not entry:
            return False
        db.delete(entry)
        db.flush()
        return True

    def list_user_entries(self, db: Session, user_id: int) -> list[KnowledgeBase]:
        statement = (
            select(KnowledgeBase)
            .where(
                KnowledgeBase.organization_id.is_(None),
                KnowledgeBase.owner_id == user_id,
                KnowledgeBase.source_type == self.SOURCE_TYPE,
            )
            .order_by(KnowledgeBase.created_at.desc(), KnowledgeBase.id.desc())
        )
        return list(db.execute(statement).scalars().all())

    def delete_user_entry(
        self,
        db: Session,
        entry_id: int,
        user_id: int,
    ) -> bool:
        entry = db.query(KnowledgeBase).filter(
            KnowledgeBase.id == entry_id,
            KnowledgeBase.organization_id.is_(None),
            KnowledgeBase.owner_id == user_id,
            KnowledgeBase.source_type == self.SOURCE_TYPE,
        ).first()
        if not entry:
            return False
        db.delete(entry)
        db.commit()
        return True

    def detach_ticket_entries(
        self,
        db: Session,
        ticket_id: int,
        user_id: int,
    ) -> None:
        """Remove private KB entries tied to a deleted ticket and unlink public/org ones."""
        private_entries = db.query(KnowledgeBase).filter(
            KnowledgeBase.owner_id == user_id,
            KnowledgeBase.source_type == self.SOURCE_TYPE,
            or_(
                KnowledgeBase.ticket_id == ticket_id,
                KnowledgeBase.source_url == f"ticket:{ticket_id}",
                KnowledgeBase.source_url.like(f"ticket:{ticket_id}:followup:%"),
            ),
        ).all()

        for entry in private_entries:
            db.delete(entry)

        # Unlink any remaining KB entries referencing this ticket to satisfy FK
        db.query(KnowledgeBase).filter(
            KnowledgeBase.ticket_id == ticket_id
        ).update({KnowledgeBase.ticket_id: None}, synchronize_session=False)
