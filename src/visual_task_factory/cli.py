from __future__ import annotations

from pathlib import Path
import click

from visual_task_factory.eval.report import report_to_markdown, save_report
from visual_task_factory.eval.runner import run_evaluation
from visual_task_factory.eval.suite import generate_benchmark_suite, load_benchmark_suite
from visual_task_factory.models.registry import list_builtin_models, resolve_model
from visual_task_factory.schemas import Difficulty, TaskFamily
from visual_task_factory.verifiers.integrity import verify_task_integrity


@click.group()
def main() -> None:
    """Visual Task Factory CLI — Generate, verify, and evaluate multimodal visual tasks."""


@main.command()
@click.option("--out", "out_dir", default="outputs/suite", show_default=True, help="Output directory for images and tasks.jsonl")
@click.option("--families", default="", help="Comma-separated families (default: all 5)")
@click.option("--difficulties", default="easy,medium,hard", show_default=True, help="Comma-separated difficulties")
@click.option("--per-combo", default=2, show_default=True, type=int, help="Tasks per (family, difficulty) pair")
@click.option("--seed", default=100, show_default=True, type=int, help="Starting random seed")
def generate(out_dir: str, families: str, difficulties: str, per_combo: int, seed: int) -> None:
    """Generate a synthetic visual task suite with pixel-verified ground truth."""
    fam_list = [TaskFamily(f.strip()) for f in families.split(",") if f.strip()] or None
    diff_list = [Difficulty(d.strip()) for d in difficulties.split(",") if d.strip()]
    tasks = generate_benchmark_suite(
        output_dir=Path(out_dir),
        families=fam_list,
        difficulties=diff_list,
        tasks_per_combo=per_combo,
        base_seed=seed,
        verify_integrity=True,
    )
    passed = sum(1 for t in tasks if t.integrity and t.integrity.passed)
    click.echo(f"Generated {len(tasks)} tasks in {out_dir} ({passed}/{len(tasks)} passed integrity verification).")


@main.command("verify-suite")
@click.argument("manifest", default="outputs/suite/tasks.jsonl")
def verify_suite(manifest: str) -> None:
    """Independently verify pixel and ground-truth consistency for an existing tasks.jsonl."""
    tasks = load_benchmark_suite(Path(manifest))
    failures = 0
    for task in tasks:
        check = verify_task_integrity(task)
        if not check.passed:
            failures += 1
            click.echo(f"FAIL {task.task_id}: {check.details}")
    click.echo(f"Verified {len(tasks)} tasks: {len(tasks) - failures} passed, {failures} failed.")
    if failures:
        raise SystemExit(1)


@main.command("eval")
@click.option("--suite-dir", default="outputs/suite", show_default=True, help="Suite directory (generated if missing)")
@click.option(
    "--models",
    default="sim-vlm-frontier,sim-vlm-light,pixel-heuristic-cv",
    show_default=True,
    help="Comma-separated model specs (e.g., gemini:gemini-2.5-flash,openai:gpt-4o,sim-vlm-frontier)",
)
@click.option("--per-combo", default=2, show_default=True, type=int, help="Tasks per (family, difficulty) if generating fresh suite")
@click.option("--seed", default=100, show_default=True, type=int)
@click.option("--report-dir", default="outputs/reports", show_default=True, help="Where to save JSON and Markdown reports")
def evaluate(suite_dir: str, models: str, per_combo: int, seed: int, report_dir: str) -> None:
    """Run multimodal models on a visual task suite and output diagnostic reports."""
    s_path = Path(suite_dir)
    manifest = s_path / "tasks.jsonl"
    if manifest.exists():
        tasks = load_benchmark_suite(manifest)
    else:
        tasks = generate_benchmark_suite(output_dir=s_path, tasks_per_combo=per_combo, base_seed=seed)

    model_objs = [resolve_model(m.strip()) for m in models.split(",") if m.strip()]
    report = run_evaluation(tasks, model_objs)
    json_path, md_path = save_report(report, Path(report_dir))

    click.echo(report_to_markdown(report))
    click.echo(f"Saved JSON report: {json_path}")
    click.echo(f"Saved Markdown report: {md_path}")


@main.command("list-models")
def list_models() -> None:
    """List built-in offline/simulated models and live adapter prefixes."""
    for m in list_builtin_models():
        tag = "[simulated]" if m["is_simulated"] else "[local CV]"
        click.echo(f"- {m['name']} {tag}: {m['description']}")
    click.echo("- gemini:<model_id> [live]: Requires GEMINI_API_KEY")
    click.echo("- openai:<model_id> [live]: Requires OPENAI_API_KEY (and optional OPENAI_BASE_URL)")


@main.command()
@click.option("--host", default="127.0.0.1", show_default=True)
@click.option("--port", default=8000, show_default=True, type=int)
def serve(host: str, port: int) -> None:
    """Launch the Visual Task Factory web dashboard."""
    import uvicorn

    uvicorn.run("visual_task_factory.web.app:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
