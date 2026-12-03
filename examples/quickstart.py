"""Quickstart example: generate a bar chart task, pixel-verify it, and evaluate a response."""

from pathlib import Path

from visual_task_factory.eval.report import report_to_markdown
from visual_task_factory.eval.runner import run_evaluation
from visual_task_factory.eval.suite import generate_benchmark_suite
from visual_task_factory.models.registry import resolve_model


def main() -> None:
    out = Path("outputs/quickstart_suite")
    tasks = generate_benchmark_suite(output_dir=out, tasks_per_combo=1, base_seed=42)
    print(f"Generated and verified {len(tasks)} visual tasks in {out}")

    models = [
        resolve_model("sim-vlm-frontier"),
        resolve_model("sim-vlm-light"),
        resolve_model("pixel-heuristic-cv"),
    ]
    report = run_evaluation(tasks, models)
    print(report_to_markdown(report))


if __name__ == "__main__":
    main()
