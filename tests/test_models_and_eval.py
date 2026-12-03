from pathlib import Path

from visual_task_factory.eval.report import report_to_markdown, save_report
from visual_task_factory.eval.runner import run_evaluation
from visual_task_factory.eval.suite import generate_benchmark_suite, load_benchmark_suite
from visual_task_factory.models.registry import resolve_model
from visual_task_factory.schemas import Difficulty, TaskFamily


def test_end_to_end_suite_and_evaluation(tmp_path: Path):
    suite_dir = tmp_path / "suite"
    tasks = generate_benchmark_suite(
        output_dir=suite_dir,
        families=[TaskFamily.BAR_CHART, TaskFamily.SPATIAL_GRID, TaskFamily.VISUAL_COUNTING],
        difficulties=[Difficulty.EASY, Difficulty.HARD],
        tasks_per_combo=1,
        base_seed=50,
    )
    assert len(tasks) == 6
    reloaded = load_benchmark_suite(suite_dir / "tasks.jsonl")
    assert len(reloaded) == 6

    models = [
        resolve_model("sim-vlm-frontier"),
        resolve_model("sim-vlm-light"),
        resolve_model("pixel-heuristic-cv"),
    ]
    report = run_evaluation(reloaded, models)
    assert report.total_tasks == 6
    assert len(report.models) == 3
    assert len(report.results) == 18

    json_path, md_path = save_report(report, tmp_path / "reports")
    assert json_path.exists()
    assert md_path.exists()
    md = report_to_markdown(report)
    assert "Leaderboard" in md
    assert "sim-vlm-frontier" in md
