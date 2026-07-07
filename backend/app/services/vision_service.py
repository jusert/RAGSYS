import json
from pathlib import Path

from app.services.llm_client import LLMClient
from app.services.rag_service import RAGService


class VisionService:
    def diagnose(self, image_path: Path) -> dict:
        llm = LLMClient()
        raw = llm.vision(
            image_path,
            "请识别图片中的设备部件、可见异常、可能故障现象，并提取适合检索维修手册的关键词。只输出 JSON，字段为 equipment_part、visible_abnormality、fault_phenomenon、query_keywords。",
        )
        try:
            parsed = json.loads(raw.strip().strip("`").removeprefix("json"))
        except Exception:
            parsed = {
                "equipment_part": "",
                "visible_abnormality": "",
                "fault_phenomenon": raw,
                "query_keywords": [raw[:80]],
            }
        keywords = parsed.get("query_keywords") or [parsed.get("fault_phenomenon", "")]
        query = " ".join(keywords)
        rag = RAGService()
        sources = rag.search(query, None, 5)
        advice = rag.answer(f"根据图片识别结果给出检修建议：{parsed}")["answer"]
        return {"recognition": parsed, "sources": sources, "advice": advice}

