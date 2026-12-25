from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from backend.app.api.dependencies import get_current_user, get_db
from backend.app.models.user import User
from backend.app.schemas.ticket import KnowledgeEntryResponse
from backend.app.services.knowledge_service import KnowledgeBaseService


router = APIRouter(
    prefix="/knowledge",
    tags=["Knowledge Base"]
)

kb_service = KnowledgeBaseService()


@router.get(
    "",
    response_model=list[KnowledgeEntryResponse]
)
def list_knowledge_entries(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return kb_service.list_user_entries(db, current_user.id)


@router.delete(
    "/{entry_id}",
    status_code=204
)
def delete_knowledge_entry(
    entry_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    deleted = kb_service.delete_user_entry(db, entry_id, current_user.id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Knowledge base entry not found."
        )
    return Response(status_code=204)
