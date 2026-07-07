import base64
import json
from pathlib import Path
from typing import Any, Iterator

import requests
from fastapi import HTTPException

from app.core.config import get_settings


class LLMClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    def health(self) -> bool:
        try:
            response = requests.get(f"{self.settings.llm_base_url}/health", timeout=0.5)
            return response.status_code < 500
        except requests.RequestException:
            return False

    def chat(self, prompt: str, system: str | None = None) -> str:
        messages = self._build_messages(prompt, system)
        return self._chat_completion(messages)

    def stream_chat(self, prompt: str, system: str | None = None) -> Iterator[str]:
        messages = self._build_messages(prompt, system)
        yield from self._stream_chat_completion(messages)

    def vision(self, image_path: Path, prompt: str) -> str:
        encoded = base64.b64encode(image_path.read_bytes()).decode("ascii")
        suffix = image_path.suffix.lower().lstrip(".") or "jpeg"
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/{suffix};base64,{encoded}"}},
                ],
            }
        ]
        return self._chat_completion(messages)

    def _chat_completion(self, messages: list[dict[str, Any]]) -> str:
        try:
            response = requests.post(
                f"{self.settings.llm_base_url}/v1/chat/completions",
                json={
                    "model": self.settings.llm_model,
                    "messages": messages,
                    "temperature": 0.2,
                    "max_tokens": self.settings.llm_max_tokens,
                },
                timeout=self.settings.request_timeout,
            )
            response.raise_for_status()
        except requests.Timeout as exc:
            raise HTTPException(
                status_code=504,
                detail=(
                    "本地大模型响应超时。模型仍在运行，但当前机器生成速度较慢；"
                    "请等待上一轮任务结束后重试，或调小 RAGSYS_LLM_MAX_TOKENS。"
                    f"原始错误：{exc}"
                ),
            ) from exc
        except requests.RequestException as exc:
            raise HTTPException(
                status_code=503,
                detail=f"LLM 服务不可用，请先启动 backend/run_llm.sh。原始错误：{exc}",
            ) from exc
        data = response.json()
        return data["choices"][0]["message"]["content"]

    def _stream_chat_completion(self, messages: list[dict[str, Any]]) -> Iterator[str]:
        try:
            with requests.post(
                f"{self.settings.llm_base_url}/v1/chat/completions",
                json={
                    "model": self.settings.llm_model,
                    "messages": messages,
                    "temperature": 0.2,
                    "max_tokens": self.settings.llm_max_tokens,
                    "stream": True,
                },
                timeout=(5, self.settings.request_timeout),
                stream=True,
            ) as response:
                response.raise_for_status()
                for raw_line in response.iter_lines(decode_unicode=False):
                    if not raw_line:
                        continue
                    try:
                        raw_line = raw_line.decode("utf-8")
                    except UnicodeDecodeError:
                        raw_line = raw_line.decode("utf-8", errors="replace")
                    line = raw_line.removeprefix("data: ").strip()
                    if line == "[DONE]":
                        break
                    try:
                        data = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    delta = data.get("choices", [{}])[0].get("delta", {})
                    content = delta.get("content")
                    if content:
                        yield content
        except requests.Timeout as exc:
            raise HTTPException(
                status_code=504,
                detail=(
                    "本地大模型流式响应超时。请等待上一轮任务结束后重试，"
                    "或调小 RAGSYS_LLM_MAX_TOKENS。"
                    f"原始错误：{exc}"
                ),
            ) from exc
        except requests.RequestException as exc:
            raise HTTPException(
                status_code=503,
                detail=f"LLM 流式服务不可用，请先启动 backend/run_llm.sh。原始错误：{exc}",
            ) from exc

    def _build_messages(self, prompt: str, system: str | None = None) -> list[dict[str, Any]]:
        messages: list[dict[str, Any]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        return messages
