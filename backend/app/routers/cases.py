from fastapi import APIRouter
from pydantic import BaseModel

from app.db.sqlite import db_session
from app.services.case_service import CaseService

router = APIRouter()


class CaseCreate(BaseModel):
    title: str
    equipment_type: str = "摩托车发动机"
    equipment_model: str = "通用"
    fault_description: str
    cause_analysis: str
    repair_solution: str
    result: str = ""


@router.post("")
def create_case(req: CaseCreate) -> dict:
    with db_session() as conn:
        cursor = conn.execute(
            """
            INSERT INTO repair_cases
            (title, equipment_type, equipment_model, fault_description, cause_analysis, repair_solution, result)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                req.title,
                req.equipment_type,
                req.equipment_model,
                req.fault_description,
                req.cause_analysis,
                req.repair_solution,
                req.result,
            ),
        )
        return {"id": cursor.lastrowid, "status": "pending"}


@router.get("")
def list_cases(status: str | None = None) -> dict:
    with db_session() as conn:
        if status:
            rows = conn.execute("SELECT * FROM repair_cases WHERE status = ? ORDER BY id DESC", (status,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM repair_cases ORDER BY id DESC").fetchall()
    return {"items": [dict(row) for row in rows]}


@router.post("/{case_id}/approve")
def approve_case(case_id: int) -> dict:
    return CaseService().approve(case_id)


@router.post("/{case_id}/reject")
def reject_case(case_id: int) -> dict:
    with db_session() as conn:
        conn.execute("UPDATE repair_cases SET status = 'rejected' WHERE id = ?", (case_id,))
    return {"ok": True}

