from __future__ import annotations

import os
import time
from pathlib import Path

from visual_task_factory.models.base import BaseVisionModel
from visual_task_factory.schemas import ModelResponse, VisualTask


class GeminiVisionModel(BaseVisionModel):
    """Live multimodal evaluation adapter using the official Google GenAI SDK."""

    def __init__(self, model_id: str = "gemini-2.5-flash", api_key: str | None = None) -> None:
        self.model_id = model_id
        self.name = f"gemini:{model_id}"
        self.is_simulated = False
        self.description = f"Google Gemini multimodal model ({model_id})."
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")

    def predict(self, task: VisualTask) -> ModelResponse:
        if not self.api_key:
            return ModelResponse(
                model_name=self.name,
                raw_text="",
                latency_ms=0.0,
                is_simulated=False,
                error="Missing GEMINI_API_KEY or GOOGLE_API_KEY.",
            )

        t0 = time.perf_counter()
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=self.api_key)
            img_bytes = Path(task.image_path).read_bytes()
            system_instruction = (
                "You are being evaluated on visual precision. Answer concisely using the exact requested format."
            )
            response = client.models.generate_content(
                model=self.model_id,
                contents=[
                    types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
                    task.prompt,
                ],
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.0,
                ),
            )
            latency_ms = round((time.perf_counter() - t0) * 1000, 1)
            return ModelResponse(
                model_name=self.name,
                raw_text=(response.text or "").strip(),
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
