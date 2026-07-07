import requests

from app.core.config import get_settings


class EmbedClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    def health(self) -> bool:
        try:
            response = requests.get(f"{self.settings.embed_base_url}/health", timeout=0.5)
            return response.status_code < 500
        except requests.RequestException:
            return False

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        response = requests.post(
            f"{self.settings.embed_base_url}/v1/embeddings",
            json={"model": self.settings.embed_model, "input": texts, "encoding_format": "float"},
            timeout=self.settings.request_timeout,
        )
        response.raise_for_status()
        data = response.json()
        return [item["embedding"] for item in data["data"]]
