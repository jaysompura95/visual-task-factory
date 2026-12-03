from __future__ import annotations

import json
from pathlib import Path

from visual_task_factory.generators.registry import GENERATOR_REGISTRY
from visual_task_factory.schemas import Difficulty, TaskFamily, VisualTask
from visual_task_factory.verifiers.integrity import verify_task_integrity


def generate_benchmark_suite(
    output_dir: Path,
    families: list[TaskFamily] | None = None,
    difficulties: list[Difficulty] | None = None,
    tasks_per_combo: int = 2,
    base_seed: int = 100,
    verify_integrity: bool = True,
) -> list[VisualTask]:
    """Generate a balanced, reproducible suite of visual tasks with verified ground truth."""
    selected_families = families or list(GENERATOR_REGISTRY.keys())
    selected_difficulties = difficulties or [Difficulty.EASY, Difficulty.MEDIUM, Difficulty.HARD]

    images_dir = output_dir / "images"
    images_dir.mkdir(parents=True, exist_ok=True)

    tasks: list[VisualTask] = []
    seed_cursor = base_seed
    for family in selected_families:
        gen = GENERATOR_REGISTRY[family]
        q_types = gen.supported_question_types
        for diff in selected_difficulties:
            for idx in range(tasks_per_combo):
                q_type = q_types[(seed_cursor + idx) % len(q_types)]
                task = gen.generate(
                    output_dir=images_dir,
                    seed=seed_cursor,
                    difficulty=diff,
                    question_type=q_type,
                )
                if verify_integrity:
                    task.integrity = verify_task_integrity(task)
                    if not task.integrity.passed:
                        raise RuntimeError(
                            f"Integrity check failed for generated task {task.task_id}: {task.integrity.details}"
                        )
                tasks.append(task)
                seed_cursor += 1

    manifest_path = output_dir / "tasks.jsonl"
    with manifest_path.open("w", encoding="utf-8") as f:
        for task in tasks:
            f.write(task.model_dump_json() + "\n")

    return tasks


def load_benchmark_suite(manifest_path: Path) -> list[VisualTask]:
    tasks: list[VisualTask] = []
    with manifest_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                tasks.append(VisualTask.model_validate(json.loads(line)))
    return tasks
