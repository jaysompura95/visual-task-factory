from pathlib import Path

from visual_task_factory.generators.registry import get_generator
from visual_task_factory.schemas import Difficulty, ErrorCategory, ModelResponse, TaskFamily
from visual_task_factory.verifiers.response import verify_response


def test_bar_chart_extraction_formats(tmp_path: Path):
    gen = get_generator(TaskFamily.BAR_CHART)
    task = gen.generate(tmp_path, seed=5, difficulty=Difficulty.EASY, question_type="tallest_bar")
    expected = str(task.answer_spec.expected)

    for raw in [
        expected,
        f"<answer>{expected}</answer>",
        f'{{"answer": "{expected}"}}',
        f"Looking closely at the chart, the tallest bar is {expected}.",
    ]:
        res = verify_response(task, ModelResponse(model_name="test", raw_text=raw))
        assert res.is_correct, f"Failed to verify '{raw}': {res.explanation}"
        assert res.score == 1.0
        assert res.error_category == ErrorCategory.NONE


def test_numeric_tolerance_and_off_by_one(tmp_path: Path):
    gen = get_generator(TaskFamily.VISUAL_COUNTING)
    task = gen.generate(tmp_path, seed=11, difficulty=Difficulty.EASY, question_type="exact_count")
    exp = int(task.answer_spec.expected)

    ok = verify_response(task, ModelResponse(model_name="test", raw_text=f"Answer: {exp}"))
    assert ok.is_correct

    off1 = verify_response(task, ModelResponse(model_name="test", raw_text=str(exp + 1)))
    assert not off1.is_correct
    assert off1.error_category == ErrorCategory.OFF_BY_ONE_COUNT


def test_coordinate_pair_and_swap_detection(tmp_path: Path):
    gen = get_generator(TaskFamily.SPATIAL_GRID)
    # Find a seed where row != col so swap test is meaningful
    task = None
    for seed in range(1, 20):
        candidate = gen.generate(tmp_path, seed=seed, difficulty=Difficulty.MEDIUM, question_type="locate_object")
        r, c = [int(x.strip()) for x in str(candidate.answer_spec.expected).strip("()").split(",")]
        if r != c:
            task = candidate
            break
    assert task is not None

    r, c = [int(x.strip()) for x in str(task.answer_spec.expected).strip("()").split(",")]
    ok = verify_response(task, ModelResponse(model_name="test", raw_text=f"Row {r}, Col {c}"))
    assert ok.is_correct

    swapped = verify_response(task, ModelResponse(model_name="test", raw_text=f"({c}, {r})"))
    assert not swapped.is_correct
    assert swapped.error_category == ErrorCategory.SPATIAL_CONFUSION


def test_refusal_and_format_failure(tmp_path: Path):
    gen = get_generator(TaskFamily.STRUCTURED_TABLE)
    task = gen.generate(tmp_path, seed=3, difficulty=Difficulty.EASY, question_type="column_sum")

    refusal = verify_response(task, ModelResponse(model_name="test", raw_text="I cannot determine this from the image."))
    assert not refusal.is_correct
    assert refusal.error_category == ErrorCategory.REFUSAL

    bad_fmt = verify_response(task, ModelResponse(model_name="test", raw_text="No numbers here at all."))
    assert not bad_fmt.is_correct
    assert bad_fmt.error_category == ErrorCategory.FORMAT_FAILURE
