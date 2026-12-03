from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
import uuid

from visual_task_factory.models.base import BaseVisionModel
from visual_task_factory.schemas import (
    ErrorCategory,
    EvaluationReport,
    ModelSummary,
    VerificationResult,
    VisualTask,
)
from visual_task_factory.verifiers.response import verify_response


def _group_accuracy(results: list[VerificationResult], key_fn) -> dict[str, float]:
    buckets: dict[str, list[bool]] = defaultdict(list)
    for r in results:
        buckets[key_fn(r)].append(r.is_correct)
    return {k: round(sum(v) / len(v), 4) for k, v in sorted(buckets.items())}


def _generate_insights(summaries: list[ModelSummary]) -> list[str]:
    insights: list[str] = []
    if not summaries:
        return insights

    ranked = sorted(summaries, key=lambda s: s.accuracy, reverse=True)
    top = ranked[0]
    insights.append(
        f"Top performer: {top.model_name} achieved {top.accuracy * 100:.1f}% accuracy "
        f"({top.correct_tasks}/{top.total_tasks} tasks, avg latency {top.mean_latency_ms:.0f} ms)."
    )

    for s in summaries:
        if s.by_family:
            weakest_fam = min(s.by_family.items(), key=lambda kv: kv[1])
            strongest_fam = max(s.by_family.items(), key=lambda kv: kv[1])
            if strongest_fam[1] > weakest_fam[1]:
                insights.append(
                    f"{s.model_name} performed best on '{strongest_fam[0]}' ({strongest_fam[1] * 100:.1f}%) "
                    f"and struggled most on '{weakest_fam[0]}' ({weakest_fam[1] * 100:.1f}%)."
                )
        non_zero_errs = {k: v for k, v in s.error_breakdown.items() if k != ErrorCategory.NONE.value and v > 0}
        if non_zero_errs:
            top_err = max(non_zero_errs.items(), key=lambda kv: kv[1])
            insights.append(f"{s.model_name} primary failure mode: {top_err[0]} ({top_err[1]} occurrences).")

    return insights


def run_evaluation(
    tasks: list[VisualTask],
    models: list[BaseVisionModel],
) -> EvaluationReport:
    """Evaluate all given models across all tasks and aggregate diagnostics."""
    all_results: list[VerificationResult] = []
    summaries: list[ModelSummary] = []

    for model in models:
        model_results: list[VerificationResult] = []
        for task in tasks:
            resp = model.predict(task)
            verdict = verify_response(task, resp)
            model_results.append(verdict)
            all_results.append(verdict)

        n = len(model_results)
        correct = sum(1 for r in model_results if r.is_correct)
        err_counts: dict[str, int] = defaultdict(int)
        for r in model_results:
            err_counts[r.error_category.value] += 1

        summaries.append(
            ModelSummary(
                model_name=model.name,
                is_simulated=model.is_simulated,
                total_tasks=n,
                correct_tasks=correct,
                accuracy=round(correct / n, 4) if n else 0.0,
                mean_score=round(sum(r.score for r in model_results) / n, 4) if n else 0.0,
                mean_latency_ms=round(sum(r.latency_ms for r in model_results) / n, 2) if n else 0.0,
                by_family=_group_accuracy(model_results, lambda r: r.family.value),
                by_difficulty=_group_accuracy(model_results, lambda r: r.difficulty.value),
                by_question_type=_group_accuracy(model_results, lambda r: r.question_type),
                error_breakdown=dict(sorted(err_counts.items())),
            )
        )

    return EvaluationReport(
        report_id=f"eval_{uuid.uuid4().hex[:10]}",
        created_at=datetime.now(timezone.utc).isoformat(),
        total_tasks=len(tasks),
        models=summaries,
        results=all_results,
        insights=_generate_insights(summaries),
    )
