from pydantic import BaseModel
from fastapi import APIRouter

from app.services.rag_service import RAGService

router = APIRouter()


class SearchRequest(BaseModel):
    query: str
    equipment_model: str | None = None
    limit: int = 5


@router.post("")
def search(req: SearchRequest) -> dict:
    return {"items": RAGService().search(req.query, req.equipment_model, req.limit)}

