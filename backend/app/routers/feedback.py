from fastapi import APIRouter
from pydantic import BaseModel

from app.db.sqlite import db_session

router = APIRouter()


class FeedbackCreate(BaseModel):
    question: str
    model_answer: str
    corrected_answer: str | None = None
    feedback_type: str


@router.post("")
def create_feedback(req: FeedbackCreate) -> dict:
    with db_session() as conn:
        cursor = conn.execute(
            """
            INSERT INTO model_feedback (question, model_answer, corrected_answer, feedback_type)
            VALUES (?, ?, ?, ?)
            """,
            (req.question, req.model_answer, req.corrected_answer, req.feedback_type),
        )
    return {"id": cursor.lastrowid, "ok": True}

