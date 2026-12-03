from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Difficulty(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class TaskFamily(str, Enum):
    BAR_CHART = "bar_chart"
    LINE_CHART = "line_chart"
    SPATIAL_GRID = "spatial_grid"
    STRUCTURED_TABLE = "structured_table"
    VISUAL_COUNTING = "visual_counting"


class GradingMode(str, Enum):
    EXACT_NORMALIZED = "exact_normalized"
    NUMERIC_TOLERANCE = "numeric_tolerance"
    COORDINATE_PAIR = "coordinate_pair"
    BOOLEAN_YES_NO = "boolean_yes_no"
    MULTIPLE_CHOICE = "multiple_choice"


class ErrorCategory(str, Enum):
    NONE = "none"
    FORMAT_FAILURE = "format_failure"
    OFF_BY_ONE_COUNT = "off_by_one_count"
    NUMERICAL_APPROXIMATION = "numerical_approximation"
    SPATIAL_CONFUSION = "spatial_confusion"
    COLOR_SHAPE_BINDING = "color_shape_binding"
    AXIS_LABEL_SWAP = "axis_label_swap"
    HALLUCINATION = "hallucination"
    REFUSAL = "refusal"
    MODEL_ERROR = "model_error"


class AnswerSpec(BaseModel):
    expected: str | int | float
    grading_mode: GradingMode
    tolerance_abs: float = 0.0
    tolerance_rel: float = 0.0
    aliases: list[str] = Field(default_factory=list)
    choices: list[str] = Field(default_factory=list)
    unit: str | None = None


class IntegrityCheck(BaseModel):
    passed: bool
    checks_run: list[str] = Field(default_factory=list)
    details: dict[str, Any] = Field(default_factory=dict)


class VisualTask(BaseModel):
    task_id: str
    family: TaskFamily
    question_type: str
    difficulty: Difficulty
    seed: int
    prompt: str
    image_path: str
    image_width: int
    image_height: int
    answer_spec: AnswerSpec
    scene_spec: dict[str, Any]
    skills_tested: list[str] = Field(default_factory=list)
    integrity: IntegrityCheck | None = None


class ModelResponse(BaseModel):
    model_name: str
    raw_text: str
    latency_ms: float = 0.0
    is_simulated: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None


class VerificationResult(BaseModel):
    task_id: str
    family: TaskFamily
    question_type: str
    difficulty: Difficulty
    model_name: str
    is_correct: bool
    score: float = Field(ge=0.0, le=1.0)
    extracted_answer: str | float | None = None
    expected_answer: str | float
    error_category: ErrorCategory = ErrorCategory.NONE
    explanation: str = ""
    latency_ms: float = 0.0
    raw_response: str = ""
    is_simulated: bool = False


class ModelSummary(BaseModel):
    model_name: str
    is_simulated: bool
    total_tasks: int
    correct_tasks: int
    accuracy: float
    mean_score: float
    mean_latency_ms: float
    by_family: dict[str, float] = Field(default_factory=dict)
    by_difficulty: dict[str, float] = Field(default_factory=dict)
    by_question_type: dict[str, float] = Field(default_factory=dict)
    error_breakdown: dict[str, int] = Field(default_factory=dict)


class EvaluationReport(BaseModel):
    report_id: str
    created_at: str
    total_tasks: int
    models: list[ModelSummary]
    results: list[VerificationResult]
    insights: list[str] = Field(default_factory=list)
