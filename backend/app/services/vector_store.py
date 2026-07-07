from app.core.config import get_settings


class VectorStore:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._collection = None

    @property
    def available(self) -> bool:
        return self.settings.chroma_dir.exists()

    @property
    def collection(self):
        if self._collection is not None:
            return self._collection
        try:
            import chromadb
            from chromadb.config import Settings
        except Exception:
            return None
        client = chromadb.PersistentClient(
            path=str(self.settings.chroma_dir),
            settings=Settings(anonymized_telemetry=False),
        )
        self._collection = client.get_or_create_collection(name="maintenance_knowledge")
        return self._collection

    def upsert(self, ids: list[str], documents: list[str], metadatas: list[dict], embeddings: list[list[float]]) -> None:
        collection = self.collection
        if collection is None:
            return
        collection.upsert(ids=ids, documents=documents, metadatas=metadatas, embeddings=embeddings)

    def query(self, embedding: list[float], n_results: int) -> list[dict]:
        collection = self.collection
        if collection is None:
            return []
        result = collection.query(query_embeddings=[embedding], n_results=n_results)
        rows: list[dict] = []
        for idx, doc in enumerate(result.get("documents", [[]])[0]):
            metadata = result.get("metadatas", [[]])[0][idx] or {}
            rows.append({"content": doc, **metadata})
        return rows
