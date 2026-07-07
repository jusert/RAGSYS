from fastapi import APIRouter

from app.db.sqlite import db_session
from app.services.embed_client import EmbedClient
from app.services.llm_client import LLMClient
from app.services.vector_store import VectorStore

router = APIRouter()


@router.get("/health")
def health() -> dict:
    with db_session() as conn:
        chunks = conn.execute("SELECT COUNT(*) AS count FROM knowledge_chunks").fetchone()["count"]
        cases_pending = conn.execute("SELECT COUNT(*) AS count FROM repair_cases WHERE status = 'pending'").fetchone()["count"]
    return {
        "status": "ok",
        "knowledge_chunks": chunks,
        "pending_cases": cases_pending,
        "llm_service": LLMClient().health(),
        "embedding_service": EmbedClient().health(),
        "chroma": VectorStore().available,
    }

