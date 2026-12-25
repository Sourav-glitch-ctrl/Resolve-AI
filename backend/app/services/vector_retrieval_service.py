from sqlalchemy import and_, or_, select

from backend.app.database.session import SessionLocal
from backend.app.models.knowledge_base import KnowledgeBase
from backend.app.rag.embeddings import MODEL_NAME, get_embedding_model


class VectorRetriever:

    def __init__(self):

        self.model = get_embedding_model()

    def search(self, query, top_k=3, user_id=None, organization_id=None):

        if not query.strip() or top_k <= 0:
            return []

        # Generate query embedding
        query_embedding = self.model.embed_query(query)

        # Calculate cosine distance
        distance = KnowledgeBase.embedding.cosine_distance(
            query_embedding.tolist()
        )

        # STRICT multi-tenant isolation (22C)
        if organization_id is not None:
            # Organization workspace: strictly only this organization's knowledge base
            visibility_filter = and_(
                KnowledgeBase.organization_id == organization_id,
                KnowledgeBase.visibility == "organization",
            )
        else:
            # Personal workspace: public baseline + this user's private verified solutions only
            base_public = and_(
                KnowledgeBase.organization_id.is_(None),
                KnowledgeBase.visibility == "public",
            )
            if user_id is not None:
                visibility_filter = or_(
                    base_public,
                    and_(
                        KnowledgeBase.organization_id.is_(None),
                        KnowledgeBase.visibility == "private",
                        KnowledgeBase.owner_id == user_id,
                    ),
                )
            else:
                visibility_filter = base_public

        statement = (
            select(
                KnowledgeBase,
                distance.label("distance")
            )
            .where(
                visibility_filter,
                KnowledgeBase.embedding_model == MODEL_NAME
            )
            .order_by(distance, KnowledgeBase.id)
            .limit(top_k)
        )

        with SessionLocal() as db:

            records = db.execute(statement).all()

            results = []

            for issue, distance_score in records:

                results.append({
                    "kb_id": issue.id,
                    "organization_id": issue.organization_id,
                    "issue_number": issue.issue_number,
                    "source_type": issue.source_type,
                    "document_name": issue.document_name,
                    "title": issue.title,
                    "body": issue.description,
                    "solution": issue.solution,
                    "labels": issue.labels,
                    "url": issue.source_url,
                    "similarity_score": round(
                        1 - float(distance_score), 4
                    )
                })

            return results

    def list_recent_org_chunks(
        self,
        organization_id: int,
        limit: int = 6,
        source_types: list[str] | None = None,
    ):
        """Return recent org KB chunks for broad document questions like 'summarize the uploaded PDF'."""
        if organization_id is None or limit <= 0:
            return []

        statement = (
            select(KnowledgeBase)
            .where(
                KnowledgeBase.organization_id == organization_id,
                KnowledgeBase.visibility == "organization",
            )
            .order_by(KnowledgeBase.created_at.desc(), KnowledgeBase.id.asc())
            .limit(limit)
        )
        if source_types:
            statement = statement.where(KnowledgeBase.source_type.in_(source_types))

        with SessionLocal() as db:
            rows = db.execute(statement).scalars().all()
            return [
                {
                    "kb_id": issue.id,
                    "organization_id": issue.organization_id,
                    "issue_number": issue.issue_number,
                    "source_type": issue.source_type,
                    "document_name": issue.document_name,
                    "title": issue.title,
                    "body": issue.description,
                    "solution": issue.solution,
                    "labels": issue.labels,
                    "url": issue.source_url,
                    "similarity_score": 1.0,
                }
                for issue in rows
            ]
