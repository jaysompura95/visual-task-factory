from __future__ import annotations

import json
import re
from typing import Any

from visual_task_factory.schemas import (
    ErrorCategory,
    GradingMode,
    ModelResponse,
    TaskFamily,
    VerificationResult,
    VisualTask,
)

REFUSAL_PATTERNS = (
    "i cannot",
    "i can't",
    "unable to determine",
    "cannot see the image",
    "as an ai",
    "not enough information",
)


def _normalize_text(text: str) -> str:
    s = text.strip().lower()
    s = re.sub(r"[\*`\"'“”‘’]", "", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip(" .,;:!?")


def _extract_candidate_text(raw_text: str) -> str:
    text = raw_text.strip()
    if not text:
        return ""

    # 1. XML <answer>...</answer>
    m = re.search(r"<answer>(.*?)</answer>", text, flags=re.IGNORECASE | re.DOTALL)
    if m:
        return m.group(1).strip()

    # 2. JSON object with "answer" key
    json_match = re.search(r"\{[^{}]*\"answer\"\s*:\s*.*?\}", text, flags=re.DOTALL)
    if json_match:
        try:
            parsed = json.loads(json_match.group(0))
            if "answer" in parsed:
                return str(parsed["answer"]).strip()
        except json.JSONDecodeError:
            pass

    # 3. Explicit "Answer:" / "Final Answer:" prefix
    ans_line = re.search(r"(?:final\s+answer|answer)\s*[:\-]\s*(.+)", text, flags=re.IGNORECASE)
    if ans_line:
        return ans_line.group(1).splitlines()[0].strip()

    # 4. Last non-empty line if concise
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if len(lines) == 1:
        return lines[0]
    return text


def _extract_number(text: str) -> float | None:
    candidate = _extract_candidate_text(text)
    cleaned = candidate.replace(",", "").replace("$", "").replace("%", "")
    # Prefer standalone numeric match in candidate
    matches = re.findall(r"[-+]?\d+(?:\.\d+)?", cleaned)
    if not matches:
        return None
    if len(matches) == 1:
        return float(matches[0])
    # If multiple numbers appear in a prose explanation, prefer the last number
    return float(matches[-1])


def _extract_coordinate(text: str) -> tuple[int, int] | None:
    candidate = _extract_candidate_text(text)
    patterns = [
        r"\(\s*(\d+)\s*,\s*(\d+)\s*\)",
        r"row\s*[:=]?\s*(\d+)\s*[,;]?\s*col(?:umn)?\s*[:=]?\s*(\d+)",
        r"r\s*(\d+)\s*c\s*(\d+)",
        r"^\s*(\d+)\s*,\s*(\d+)\s*$",
    ]
    for pat in patterns:
        m = re.search(pat, candidate, flags=re.IGNORECASE)
        if m:
            return int(m.group(1)), int(m.group(2))
    return None


def _match_choice_in_text(text: str, choices: list[str]) -> str | None:
    norm = _normalize_text(text)
    # Exact match first
    for ch in choices:
        if norm == _normalize_text(ch):
            return ch
    # Substring word-boundary match (longest choice first to avoid partial match)
    found = []
    for ch in sorted(choices, key=len, reverse=True):
        c_norm = _normalize_text(ch)
        if re.search(rf"(?<![a-z0-9]){re.escape(c_norm)}(?![a-z0-9])", norm):
            found.append(ch)
    if len(found) == 1:
        return found[0]
    return None


def _classify_numeric_error(task: VisualTask, pred: float, expected: float) -> ErrorCategory:
    diff = abs(pred - expected)
    if task.family == TaskFamily.VISUAL_COUNTING or "count" in task.question_type:
        if diff == 1.0:
            return ErrorCategory.OFF_BY_ONE_COUNT
        return ErrorCategory.HALLUCINATION if diff >= 4 else ErrorCategory.NUMERICAL_APPROXIMATION
    if task.family in (TaskFamily.BAR_CHART, TaskFamily.LINE_CHART):
        return ErrorCategory.NUMERICAL_APPROXIMATION if diff <= 12 else ErrorCategory.AXIS_LABEL_SWAP
    return ErrorCategory.NUMERICAL_APPROXIMATION


def verify_response(task: VisualTask, response: ModelResponse) -> VerificationResult:
    """Evaluate a model's raw text response against the independently verified AnswerSpec."""
    spec = task.answer_spec
    raw = response.raw_text or ""

    if response.error:
        return VerificationResult(
            task_id=task.task_id,
            family=task.family,
            question_type=task.question_type,
            difficulty=task.difficulty,
            model_name=response.model_name,
            is_correct=False,
            score=0.0,
            extracted_answer=None,
            expected_answer=spec.expected,
            error_category=ErrorCategory.MODEL_ERROR,
            explanation=f"Model call failed: {response.error}",
            latency_ms=response.latency_ms,
            raw_response=raw,
            is_simulated=response.is_simulated,
        )

    low_raw = raw.lower()
    if any(p in low_raw for p in REFUSAL_PATTERNS) and len(raw) < 220:
        return VerificationResult(
            task_id=task.task_id,
            family=task.family,
            question_type=task.question_type,
            difficulty=task.difficulty,
            model_name=response.model_name,
            is_correct=False,
            score=0.0,
            extracted_answer=None,
            expected_answer=spec.expected,
            error_category=ErrorCategory.REFUSAL,
            explanation="Model refused or claimed insufficient information.",
            latency_ms=response.latency_ms,
            raw_response=raw,
            is_simulated=response.is_simulated,
        )

    mode = spec.grading_mode
    if mode == GradingMode.NUMERIC_TOLERANCE:
        expected_num = float(spec.expected)
        pred_num = _extract_number(raw)
        if pred_num is None:
            return VerificationResult(
                task_id=task.task_id,
                family=task.family,
                question_type=task.question_type,
                difficulty=task.difficulty,
                model_name=response.model_name,
                is_correct=False,
                score=0.0,
                extracted_answer=None,
                expected_answer=spec.expected,
                error_category=ErrorCategory.FORMAT_FAILURE,
                explanation="Could not extract a numeric answer from model output.",
                latency_ms=response.latency_ms,
                raw_response=raw,
                is_simulated=response.is_simulated,
            )

        abs_err = abs(pred_num - expected_num)
        tol = max(spec.tolerance_abs, abs(expected_num) * spec.tolerance_rel)
        is_correct = abs_err <= tol + 1e-9
        score = 1.0 if is_correct else max(0.0, round(1.0 - abs_err / max(1.0, abs(expected_num)), 3))
        if not is_correct and abs_err <= tol + 1e-9:
            score = 1.0
        # Keep strict binary vs soft partial score bounded nicely
        if not is_correct and score >= 0.99:
            score = 0.9

        err_cat = ErrorCategory.NONE if is_correct else _classify_numeric_error(task, pred_num, expected_num)
        extracted_display: int | float = int(pred_num) if pred_num.is_integer() else round(pred_num, 4)
        exp_display: Any = int(expected_num) if expected_num.is_integer() else expected_num
        expl = (
            f"Exact/within tolerance (±{tol:g}): predicted {extracted_display}, expected {exp_display}."
            if is_correct
            else f"Numeric mismatch: predicted {extracted_display}, expected {exp_display} (abs_err={abs_err:g}, tol={tol:g})."
        )
        return VerificationResult(
            task_id=task.task_id,
            family=task.family,
            question_type=task.question_type,
            difficulty=task.difficulty,
            model_name=response.model_name,
            is_correct=is_correct,
            score=score if is_correct else min(0.5, score),
            extracted_answer=extracted_display,
            expected_answer=spec.expected,
            error_category=err_cat,
            explanation=expl,
            latency_ms=response.latency_ms,
            raw_response=raw,
            is_simulated=response.is_simulated,
        )

    if mode == GradingMode.COORDINATE_PAIR:
        exp_coord = _extract_coordinate(str(spec.expected))
        pred_coord = _extract_coordinate(raw)
        if pred_coord is None:
            return VerificationResult(
                task_id=task.task_id,
                family=task.family,
                question_type=task.question_type,
                difficulty=task.difficulty,
                model_name=response.model_name,
                is_correct=False,
                score=0.0,
                extracted_answer=None,
                expected_answer=spec.expected,
                error_category=ErrorCategory.FORMAT_FAILURE,
                explanation="Could not parse a (row, col) coordinate pair.",
                latency_ms=response.latency_ms,
                raw_response=raw,
                is_simulated=response.is_simulated,
            )
        is_correct = pred_coord == exp_coord
        if is_correct:
            return VerificationResult(
                task_id=task.task_id,
                family=task.family,
                question_type=task.question_type,
                difficulty=task.difficulty,
                model_name=response.model_name,
                is_correct=True,
                score=1.0,
                extracted_answer=f"({pred_coord[0]}, {pred_coord[1]})",
                expected_answer=spec.expected,
                error_category=ErrorCategory.NONE,
                explanation=f"Coordinate {pred_coord} matches ground truth.",
                latency_ms=response.latency_ms,
                raw_response=raw,
                is_simulated=response.is_simulated,
            )

        swapped = exp_coord is not None and pred_coord == (exp_coord[1], exp_coord[0])
        expl = (
            f"Swapped row/col coordinates: predicted {pred_coord}, expected {exp_coord}."
            if swapped
            else f"Coordinate mismatch: predicted {pred_coord}, expected {exp_coord}."
        )
        return VerificationResult(
            task_id=task.task_id,
            family=task.family,
            question_type=task.question_type,
            difficulty=task.difficulty,
            model_name=response.model_name,
            is_correct=False,
            score=0.25 if swapped else 0.0,
            extracted_answer=f"({pred_coord[0]}, {pred_coord[1]})",
            expected_answer=spec.expected,
            error_category=ErrorCategory.SPATIAL_CONFUSION,
            explanation=expl,
            latency_ms=response.latency_ms,
            raw_response=raw,
            is_simulated=response.is_simulated,
        )

    # EXACT_NORMALIZED / BOOLEAN / MULTIPLE_CHOICE
    candidate = _extract_candidate_text(raw)
    norm_pred = _normalize_text(candidate)
    norm_exp = _normalize_text(str(spec.expected))
    norm_aliases = {_normalize_text(a) for a in spec.aliases}

    if spec.choices:
        matched = _match_choice_in_text(candidate, spec.choices)
        if matched is not None:
            norm_pred = _normalize_text(matched)
            candidate = matched

    is_correct = norm_pred == norm_exp or norm_pred in norm_aliases
    if not is_correct and spec.choices and norm_pred != norm_exp:
        # Check if expected appears uniquely in raw text
        matched_raw = _match_choice_in_text(raw, spec.choices)
        if matched_raw is not None:
            candidate = matched_raw
            norm_pred = _normalize_text(matched_raw)
            is_correct = norm_pred == norm_exp

    if is_correct:
        err_cat = ErrorCategory.NONE
        expl = f"Normalized answer '{candidate}' matches expected '{spec.expected}'."
    else:
        if task.family == TaskFamily.SPATIAL_GRID and task.question_type == "relative_direction":
            err_cat = ErrorCategory.SPATIAL_CONFUSION
        elif task.family in (TaskFamily.BAR_CHART, TaskFamily.LINE_CHART):
            err_cat = ErrorCategory.AXIS_LABEL_SWAP
        elif task.family == TaskFamily.VISUAL_COUNTING:
            err_cat = ErrorCategory.COLOR_SHAPE_BINDING
        else:
            err_cat = ErrorCategory.HALLUCINATION
        expl = f"Mismatch: extracted '{candidate}', expected '{spec.expected}'."

    return VerificationResult(
        task_id=task.task_id,
        family=task.family,
        question_type=task.question_type,
        difficulty=task.difficulty,
        model_name=response.model_name,
        is_correct=is_correct,
        score=1.0 if is_correct else 0.0,
        extracted_answer=candidate or None,
        expected_answer=spec.expected,
        error_category=err_cat,
        explanation=expl,
        latency_ms=response.latency_ms,
        raw_response=raw,
        is_simulated=response.is_simulated,
    )
