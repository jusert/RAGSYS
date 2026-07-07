from fastapi import APIRouter

from app.db.sqlite import db_session

router = APIRouter()


@router.get("")
def workflows(equipment_type: str = "摩托车发动机", maintenance_level: str = "常规检修") -> dict:
    with db_session() as conn:
        workflow = conn.execute(
            """
            SELECT * FROM workflows
            WHERE equipment_type = ? AND maintenance_level = ?
            ORDER BY id LIMIT 1
            """,
            (equipment_type, maintenance_level),
        ).fetchone()
        if workflow is None:
            return {"items": []}
        steps = conn.execute(
            "SELECT step_no, step_title, step_content, safety_notice, required_tools, check_item FROM workflow_steps WHERE workflow_id = ? ORDER BY step_no",
            (workflow["id"],),
        ).fetchall()
    data = dict(workflow)
    data["steps"] = [dict(row) for row in steps]
    return data

