from __future__ import annotations

from pathlib import Path
from visual_task_factory.schemas import ErrorCategory, EvaluationReport


def report_to_markdown(report: EvaluationReport) -> str:
    lines = [
        f"# Visual Task Factory — Evaluation Report (`{report.report_id}`)",
        "",
        f"- **Generated:** {report.created_at}",
        f"- **Total Tasks:** {report.total_tasks}",
        f"- **Models Evaluated:** {len(report.models)}",
        "",
        "## Leaderboard",
        "",
        "| Model | Mode | Accuracy | Mean Score | Avg Latency (ms) |",
        "| --- | --- | ---: | ---: | ---: |",
    ]

    for m in sorted(report.models, key=lambda x: x.accuracy, reverse=True):
        mode = "Simulated Profile" if m.is_simulated else "Live / Heuristic"
        lines.append(
            f"| `{m.model_name}` | {mode} | {m.accuracy * 100:.1f}% ({m.correct_tasks}/{m.total_tasks}) | "
            f"{m.mean_score:.3f} | {m.mean_latency_ms:.1f} |"
        )

    lines.extend(["", "## Accuracy by Task Family", ""])
    families = sorted({fam for m in report.models for fam in m.by_family.keys()})
    if families:
        header = "| Model | " + " | ".join(families) + " |"
        sep = "| --- | " + " | ".join(["---:" for _ in families]) + " |"
        lines.extend([header, sep])
        for m in report.models:
            vals = [f"{m.by_family.get(f, 0.0) * 100:.1f}%" for f in families]
            lines.append(f"| `{m.model_name}` | " + " | ".join(vals) + " |")

    lines.extend(["", "## Accuracy by Difficulty", ""])
    diffs = ["easy", "medium", "hard"]
    lines.extend(["| Model | Easy | Medium | Hard |", "| --- | ---: | ---: | ---: |"])
    for m in report.models:
        lines.append(
            f"| `{m.model_name}` | "
            + " | ".join(f"{m.by_difficulty.get(d, 0.0) * 100:.1f}%" for d in diffs)
            + " |"
        )

    lines.extend(["", "## Failure Mode Diagnostics", ""])
    for m in report.models:
        errs = {k: v for k, v in m.error_breakdown.items() if k != ErrorCategory.NONE.value and v > 0}
        if errs:
            err_str = ", ".join(f"`{k}`: {v}" for k, v in sorted(errs.items(), key=lambda kv: -kv[1]))
        else:
            err_str = "None"
        lines.append(f"- **`{m.model_name}`**: {err_str}")

    if report.insights:
        lines.extend(["", "## Key Diagnostic Insights", ""])
        for ins in report.insights:
            lines.append(f"- {ins}")

    lines.append("")
    return "\n".join(lines)


def save_report(report: EvaluationReport, output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / f"{report.report_id}.json"
    md_path = output_dir / f"{report.report_id}.md"
    json_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    md_path.write_text(report_to_markdown(report), encoding="utf-8")
    return json_path, md_path
