from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from pypdf import PdfReader

from app.db.sqlite import db_session, init_db
from app.services.embed_client import EmbedClient
from app.services.vector_store import VectorStore


def chunk_text(text: str, size: int = 500, overlap: int = 80) -> list[str]:
    compact = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    chunks: list[str] = []
    start = 0
    while start < len(compact):
        chunk = compact[start : start + size]
        if len(chunk.strip()) > 50:
            chunks.append(chunk)
        start += max(1, size - overlap)
    return chunks


def ingest(pdf_path: Path) -> None:
    init_db()
    reader = PdfReader(str(pdf_path))
    with db_session() as conn:
        cursor = conn.execute(
            "INSERT OR IGNORE INTO documents (title, source_path) VALUES (?, ?)",
            (pdf_path.name, str(pdf_path)),
        )
        document_id = cursor.lastrowid
        if not document_id:
            document_id = conn.execute(
                "SELECT id FROM documents WHERE title = ? AND source_path = ?",
                (pdf_path.name, str(pdf_path)),
            ).fetchone()["id"]
        conn.execute("DELETE FROM knowledge_chunks WHERE document_id = ?", (document_id,))
        rows: list[tuple] = []
        for page_index, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            for chunk in chunk_text(text):
                rows.append((document_id, "manual", pdf_path.name, page_index, "维修手册", chunk, "摩托车发动机", "通用"))
        conn.executemany(
            """
            INSERT INTO knowledge_chunks
            (document_id, source_type, title, page, section, content, equipment_type, equipment_model)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        chunk_rows = conn.execute(
            "SELECT id, title, page, section, content FROM knowledge_chunks WHERE document_id = ?",
            (document_id,),
        ).fetchall()
    print(f"SQLite 入库完成：{len(chunk_rows)} 个文本块")
    try:
        texts = [row["content"] for row in chunk_rows]
        embeddings = EmbedClient().embed_texts(texts)
        VectorStore().upsert(
            ids=[f"manual-{row['id']}" for row in chunk_rows],
            documents=texts,
            metadatas=[
                {"id": row["id"], "title": row["title"], "page": row["page"], "section": row["section"], "source_type": "manual"}
                for row in chunk_rows
            ],
            embeddings=embeddings,
        )
        print("Chroma 向量入库完成")
    except Exception as exc:
        print(f"Embedding/Chroma 未完成，已保留 SQLite 关键词检索能力：{exc}")


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("backend/data/manuals/摩托车发动机维修手册.pdf")
    ingest(target)
