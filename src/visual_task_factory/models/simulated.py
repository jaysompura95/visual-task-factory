from __future__ import annotations

import hashlib
import random
from visual_task_factory.models.base import BaseVisionModel
from visual_task_factory.schemas import Difficulty, ModelResponse, TaskFamily, VisualTask


class SimulatedVLMModel(BaseVisionModel):
    """Calibrated synthetic VLM profile for offline reproducible benchmarking.

    Always labeled `is_simulated=True` so benchmark reports clearly distinguish
    simulated profiles from live API models.
    """

    def __init__(self, profile: str = "frontier") -> None:
        self.profile = profile
        self.is_simulated = True
        if profile == "frontier":
            self.name = "sim-vlm-frontier"
            self.description = "Simulated strong VLM (~86% avg, realistic hard-tier counting/crossover slips)."
            self._base_acc = {Difficulty.EASY: 0.96, Difficulty.MEDIUM: 0.88, Difficulty.HARD: 0.72}
        else:
            self.name = "sim-vlm-light"
            self.description = "Simulated lightweight VLM (~58% avg, frequent spatial/binding/off-by-one errors)."
            self._base_acc = {Difficulty.EASY: 0.78, Difficulty.MEDIUM: 0.56, Difficulty.HARD: 0.36}

    def predict(self, task: VisualTask) -> ModelResponse:
        seed_val = int(hashlib.sha256(f"{self.name}:{task.task_id}".encode()).hexdigest()[:12], 16)
        rng = random.Random(seed_val)

        p_correct = self._base_acc[task.difficulty]
        # Realistic multimodal difficulty modifiers
        if task.family == TaskFamily.VISUAL_COUNTING and task.difficulty == Difficulty.HARD:
            p_correct -= 0.14
        if task.family == TaskFamily.SPATIAL_GRID and task.question_type in ("relative_direction", "manhattan_distance"):
            p_correct -= 0.08
        if task.question_type == "crossover_count":
            p_correct -= 0.12

        exp = task.answer_spec.expected
        if rng.random() <= p_correct:
            raw = str(exp)
            latency = rng.uniform(280, 620) if self.profile == "frontier" else rng.uniform(140, 320)
            return ModelResponse(model_name=self.name, raw_text=raw, latency_ms=round(latency, 1), is_simulated=True)

        # Realistic failure mode synthesis
        if task.family == TaskFamily.VISUAL_COUNTING and isinstance(exp, int):
            delta = rng.choice([-1, 1]) if self.profile == "frontier" else rng.choice([-2, -1, 1, 2])
            raw = str(max(1, exp + delta))
        elif task.family == TaskFamily.SPATIAL_GRID and task.question_type == "locate_object":
            # Swap row/col or shift by 1
            parts = [int(x.strip()) for x in str(exp).strip("()").split(",")]
            if rng.random() < 0.5 and parts[0] != parts[1]:
                raw = f"({parts[1]}, {parts[0]})"
            else:
                raw = f"({max(1, parts[0] + rng.choice([-1, 1]))}, {parts[1]})"
        elif task.answer_spec.choices:
            others = [c for c in task.answer_spec.choices if str(c) != str(exp)]
            raw = str(rng.choice(others)) if others else str(exp)
        elif isinstance(exp, (int, float)):
            offset = rng.choice([-4, -2, -1, 1, 2, 5])
            raw = str(max(0, int(round(float(exp) + offset))))
        else:
            raw = "blue square"

        latency = rng.uniform(320, 740) if self.profile == "frontier" else rng.uniform(160, 380)
        return ModelResponse(model_name=self.name, raw_text=raw, latency_ms=round(latency, 1), is_simulated=True)
