from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "设备检修知识检索与作业辅助系统"
    base_dir: Path = Path(__file__).resolve().parents[3]
    data_dir: Path = base_dir / "backend" / "data"
    db_path: Path = data_dir / "app.db"
    chroma_dir: Path = data_dir / "chroma"
    manual_dir: Path = data_dir / "manuals"
    upload_dir: Path = data_dir / "uploads"
    llm_base_url: str = "http://127.0.0.1:8081"
    embed_base_url: str = "http://127.0.0.1:8082"
    llm_model: str = "qwen-vl"
    embed_model: str = "bge-small"
    request_timeout: int = 300
    llm_max_tokens: int = 220
    rag_top_k: int = 3
    rag_chunk_chars: int = 450

    model_config = SettingsConfigDict(env_file=".env", env_prefix="RAGSYS_")


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    for path in (settings.data_dir, settings.chroma_dir, settings.manual_dir, settings.upload_dir):
        path.mkdir(parents=True, exist_ok=True)
    return settings
