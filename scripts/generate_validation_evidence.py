"""Generate reproducible sample_outputs/ (45 tasks + evaluation reports) for hackathon submission."""

from pathlib import Path

from visual_task_factory.eval.report import report_to_markdown, save_report
from visual_task_factory.eval.runner import run_evaluation
from visual_task_factory.eval.suite import generate_benchmark_suite
from visual_task_factory.models.registry import resolve_model


def main() -> None:
    suite_dir = Path("sample_outputs/suite")
    report_dir = Path("sample_outputs/reports")

    tasks = generate_benchmark_suite(
        output_dir=suite_dir,
        tasks_per_combo=3,
        base_seed=200,
        verify_integrity=True,
    )
    print(f"Generated {len(tasks)} verified tasks in {suite_dir}")

    models = [
        resolve_model("sim-vlm-frontier"),
        resolve_model("sim-vlm-light"),
        resolve_model("pixel-heuristic-cv"),
    ]
    report = run_evaluation(tasks, models)
    json_path, md_path = save_report(report, report_dir)
    # Also write stable canonical paths for judges
    (report_dir / "latest_report.json").write_text(json_path.read_text(encoding="utf-8"), encoding="utf-8")
    (report_dir / "latest_report.md").write_text(report_to_markdown(report), encoding="utf-8")
    print(report_to_markdown(report))


if __name__ == "__main__":
    main()
