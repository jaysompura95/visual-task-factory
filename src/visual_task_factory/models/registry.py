from __future__ import annotations

from visual_task_factory.models.base import BaseVisionModel
from visual_task_factory.models.gemini import GeminiVisionModel
from visual_task_factory.models.openai_compat import OpenAICompatibleVisionModel
from visual_task_factory.models.pixel_heuristic import PixelHeuristicCVModel
from visual_task_factory.models.simulated import SimulatedVLMModel


BUILTIN_MODELS: dict[str, BaseVisionModel] = {
    "pixel-heuristic-cv": PixelHeuristicCVModel(),
    "sim-vlm-frontier": SimulatedVLMModel("frontier"),
    "sim-vlm-light": SimulatedVLMModel("light"),
}


def resolve_model(
    spec: str,
    gemini_api_key: str | None = None,
    openai_api_key: str | None = None,
    openai_base_url: str | None = None,
) -> BaseVisionModel:
    if spec in BUILTIN_MODELS:
        return BUILTIN_MODELS[spec]
    if spec.startswith("gemini:"):
        return GeminiVisionModel(model_id=spec.split(":", 1)[1], api_key=gemini_api_key)
    if spec.startswith("openai:"):
        return OpenAICompatibleVisionModel(
            model_id=spec.split(":", 1)[1],
            api_key=openai_api_key,
            base_url=openai_base_url,
        )
    raise ValueError(
        f"Unknown model spec '{spec}'. Choose one of {list(BUILTIN_MODELS.keys())} "
        "or prefix with 'gemini:<model>' / 'openai:<model>'."
    )


def list_builtin_models() -> list[dict]:
    return [
        {
            "name": m.name,
            "is_simulated": m.is_simulated,
            "description": m.description,
        }
        for m in BUILTIN_MODELS.values()
    ]
