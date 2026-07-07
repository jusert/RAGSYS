import json

from pydantic import BaseModel
from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.services.rag_service import RAGService

router = APIRouter()


class ChatRequest(BaseModel):
    question: str
    equipment_model: str | None = None


@router.post("")
def chat(req: ChatRequest) -> dict:
    return RAGService().answer(req.question, req.equipment_model)


@router.post("/stream")
def stream_chat(req: ChatRequest) -> StreamingResponse:
    def event_stream():
        sources, chunks = RAGService().stream_answer(req.question, req.equipment_model)
        yield f"event: sources\ndata: {json.dumps(sources, ensure_ascii=False)}\n\n"
        try:
            for chunk in chunks:
                yield f"event: delta\ndata: {json.dumps(chunk, ensure_ascii=False)}\n\n"
            yield "event: done\ndata: {}\n\n"
        except Exception as exc:
            yield f"event: error\ndata: {json.dumps(str(exc), ensure_ascii=False)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream; charset=utf-8")
