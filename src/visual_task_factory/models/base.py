from __future__ import annotations

from abc import ABC, abstractmethod
from visual_task_factory.schemas import ModelResponse, VisualTask


class BaseVisionModel(ABC):
    name: str
    is_simulated: bool = False
    description: str = ""

    @abstractmethod
    def predict(self, task: VisualTask) -> ModelResponse:
        """Inspect task.image_path and task.prompt and produce a ModelResponse."""
