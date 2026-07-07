from app.db.sqlite import db_session
from app.services.embed_client import EmbedClient
from app.services.llm_client import LLMClient
from app.services.vector_store import VectorStore


class RAGService:
    def __init__(self) -> None:
        self.embed = EmbedClient()
        self.llm = LLMClient()
        self.vector_store = VectorStore()

    def search(self, query: str, equipment_model: str | None = None, limit: int = 5) -> list[dict]:
        if self.embed.health():
            try:
                embedding = self.embed.embed_texts([query])[0]
                vector_rows = self.vector_store.query(embedding, limit)
                if vector_rows:
                    return vector_rows
            except Exception:
                pass
        return self.keyword_search(query, equipment_model, limit)

    def keyword_search(self, query: str, equipment_model: str | None, limit: int) -> list[dict]:
        terms = " OR ".join([part for part in query.replace("，", " ").replace(",", " ").split() if part])
        if not terms:
            terms = query
        with db_session() as conn:
            sql = """
                SELECT kc.id, kc.title, kc.page, kc.section, kc.content, kc.equipment_type, kc.equipment_model
                FROM knowledge_chunks_fts fts
                JOIN knowledge_chunks kc ON kc.id = fts.rowid
                WHERE knowledge_chunks_fts MATCH ?
            """
            params: list[object] = [terms]
            if equipment_model:
                sql += " AND (kc.equipment_model = ? OR kc.equipment_model = '通用')"
                params.append(equipment_model)
            sql += " LIMIT ?"
            params.append(limit)
            try:
                rows = conn.execute(sql, params).fetchall()
            except Exception:
                rows = conn.execute(
                    """
                    SELECT id, title, page, section, content, equipment_type, equipment_model
                    FROM knowledge_chunks
                    WHERE content LIKE ? OR title LIKE ?
                    LIMIT ?
                    """,
                    (f"%{query}%", f"%{query}%", limit),
                ).fetchall()
        return [dict(row) for row in rows]

    def answer(self, question: str, equipment_model: str | None = None) -> dict:
        prompt, sources = self.build_prompt(question, equipment_model)
        answer = self.llm.chat(prompt)
        return {"answer": answer, "sources": sources}

    def stream_answer(self, question: str, equipment_model: str | None = None):
        prompt, sources = self.build_prompt(question, equipment_model)
        return sources, self.llm.stream_chat(prompt)

    def build_prompt(self, question: str, equipment_model: str | None = None) -> tuple[str, list[dict]]:
        settings = self.llm.settings
        sources = self.search(question, equipment_model, settings.rag_top_k)
        retrieved = "\n\n".join(
            f"来源：{item.get('title')} 第{item.get('page') or '-'}页\n{(item.get('content') or '')[:settings.rag_chunk_chars]}"
            for item in sources
        )
        prompt = f"""你是设备检修作业辅助系统。请只依据【检索资料】回答，不要编造。
用简洁中文输出，控制在 300 字以内，包含：
1. 优先检查项
2. 处理建议
3. 安全注意事项
4. 参考来源页码

【用户问题】
{question}

【检索资料】
{retrieved or '当前知识库未找到相关片段。'}
"""
        return prompt, sources
