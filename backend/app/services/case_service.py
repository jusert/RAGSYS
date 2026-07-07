from app.db.sqlite import db_session
from app.services.embed_client import EmbedClient
from app.services.vector_store import VectorStore


def case_to_content(row: dict) -> str:
    return "\n".join(
        [
            f"案例：{row.get('title')}",
            f"设备：{row.get('equipment_type')} {row.get('equipment_model')}",
            f"故障现象：{row.get('fault_description')}",
            f"原因分析：{row.get('cause_analysis')}",
            f"维修方案：{row.get('repair_solution')}",
            f"处理结果：{row.get('result')}",
        ]
    )


class CaseService:
    def approve(self, case_id: int) -> dict:
        with db_session() as conn:
            row = conn.execute("SELECT * FROM repair_cases WHERE id = ?", (case_id,)).fetchone()
            if row is None:
                return {"ok": False, "message": "案例不存在"}
            conn.execute("UPDATE repair_cases SET status = 'approved' WHERE id = ?", (case_id,))
            data = dict(row)
            content = case_to_content(data)
            cursor = conn.execute(
                """
                INSERT INTO knowledge_chunks
                (document_id, source_type, title, page, section, content, equipment_type, equipment_model)
                VALUES (NULL, 'case', ?, NULL, '检修案例', ?, ?, ?)
                """,
                (data["title"], content, data["equipment_type"], data["equipment_model"]),
            )
            chunk_id = cursor.lastrowid
        try:
            embedding = EmbedClient().embed_texts([content])[0]
            VectorStore().upsert(
                ids=[f"case-{case_id}-{chunk_id}"],
                documents=[content],
                metadatas=[{"id": chunk_id, "title": data["title"], "source_type": "case"}],
                embeddings=[embedding],
            )
        except Exception:
            pass
        return {"ok": True, "message": "案例已审核通过并写入知识库"}

