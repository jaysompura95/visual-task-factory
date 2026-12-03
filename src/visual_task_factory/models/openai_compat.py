from __future__ import annotations

import base64
import os
import time
from pathlib import Path
import httpx

from visual_task_factory.models.base import BaseVisionModel
from visual_task_factory.schemas import ModelResponse, VisualTask


class OpenAICompatibleVisionModel(BaseVisionModel):
    """Live multimodal adapter for OpenAI, OpenRouter, Ollama, or vLLM vision APIs."""

    def __init__(
        self,
        model_id: str = "gpt-4o-mini",
        api_key: str | None = None,
        base_url: str | None = None,
    ) -> None:
        self.model_id = model_id
        self.name = f"openai:{model_id}"
        self.is_simulated = False
        self.description = f"OpenAI-compatible multimodal model ({model_id})."
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        self.base_url = (base_url or os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")

    def predict(self, task: VisualTask) -> ModelResponse:
        if not self.api_key and "localhost" not in self.base_url and "127.0.0.1" not in self.base_url:
            return ModelResponse(
                model_name=self.name,
                raw_text="",
                latency_ms=0.0,
                is_simulated=False,
                error="Missing OPENAI_API_KEY.",
            )

        t0 = time.perf_counter()
        try:
            b64 = base64.b64encode(Path(task.image_path).read_bytes()).decode("ascii")
            headers = {"Content-Type": "application/json"}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"

            payload = {
                "model": self.model_id,
                "temperature": 0.0,
                "max_tokens": 128,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are being evaluated on visual precision. Respond concisely in the exact requested format.",
                    },
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": task.prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                        ],
                    },
                ],
            }
            with httpx.Client(timeout=45.0) as client:
                resp = client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
            text = data["choices"][0]["message"]["content"]
            latency_ms = round((time.perf_counter() - t0) * 1000, 1)
            return ModelResponse(
                model_name=self.name,
                raw_text=(text or "").strip(),
                latency_ms=latency_ms,
                is_simulated=False,
            )
        except Exception as exc:
            latency_ms = round((time.perf_counter() - t0) * 1000, 1)
            return ModelResponse(
                model_name=self.name,
                raw_text="",
                latency_ms=latency_ms,
                is_simulated=False,
                error=str(exc),
            )
