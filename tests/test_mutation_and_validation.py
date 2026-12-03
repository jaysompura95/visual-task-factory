"""Mutation tests proving integrity and response verifiers detect deliberately broken implementations."""

from pathlib import Path
import numpy as np
from PIL import Image

from visual_task_factory.generators.registry import get_generator
from visual_task_factory.schemas import Difficulty, ErrorCategory, ModelResponse, TaskFamily
from visual_task_factory.verifiers.integrity import verify_task_integrity
from visual_task_factory.verifiers.response import verify_response


def test_mutation_corrupted_bar_chart_answer_detected(tmp_path: Path):
    gen = get_generator(TaskFamily.BAR_CHART)
    task = gen.generate(tmp_path, seed=21, difficulty=Difficulty.EASY, question_type="tallest_bar")
    assert verify_task_integrity(task).passed

    # Mutation 1: Corrupt ground-truth answer to a non-tallest category
    wrong_cat = [c for c in task.answer_spec.choices if c != task.answer_spec.expected][0]
    mutated = task.model_copy(deep=True)
    mutated.answer_spec.expected = wrong_cat
    check = verify_task_integrity(mutated)
    assert not check.passed, "Integrity verifier failed to catch corrupted ground truth!"


def test_mutation_tampered_bar_pixels_detected(tmp_path: Path):
    gen = get_generator(TaskFamily.BAR_CHART)
    task = gen.generate(tmp_path, seed=22, difficulty=Difficulty.EASY, question_type="tallest_bar")
    assert verify_task_integrity(task).passed

    # Mutation 2: Erase bar pixels in the PNG image (whiteout tallest bar)
    tallest = next(b for b in task.scene_spec["bars"] if b["category"] == task.answer_spec.expected)
    x0, y0, x1, y1 = tallest["bbox"]
    with Image.open(task.image_path) as im:
        arr = np.array(im.convert("RGB"))
    arr[y0:y1, x0:x1] = [250, 251, 253]
    Image.fromarray(arr).save(task.image_path)

    check = verify_task_integrity(task)
    assert not check.passed, "Integrity verifier failed to catch erased bar pixels in PNG!"


def test_mutation_tampered_spatial_grid_object_detected(tmp_path: Path):
    gen = get_generator(TaskFamily.SPATIAL_GRID)
    task = gen.generate(tmp_path, seed=15, difficulty=Difficulty.MEDIUM, question_type="locate_object")
    assert verify_task_integrity(task).passed

    # Mutation 3: Erase first grid item from rendered PNG
    item = task.scene_spec["items"][0]
    x0, y0, x1, y1 = item["bbox"]
    with Image.open(task.image_path) as im:
        arr = np.array(im.convert("RGB"))
    arr[y0:y1, x0:x1] = [255, 255, 255]
    Image.fromarray(arr).save(task.image_path)

    check = verify_task_integrity(task)
    assert not check.passed, "Integrity verifier failed to catch missing spatial grid object!"


def test_mutation_broken_counting_ground_truth_detected(tmp_path: Path):
    gen = get_generator(TaskFamily.VISUAL_COUNTING)
    task = gen.generate(tmp_path, seed=31, difficulty=Difficulty.MEDIUM, question_type="exact_count")
    assert verify_task_integrity(task).passed

    # Mutation 4: Off-by-one ground truth corruption
    mutated = task.model_copy(deep=True)
    mutated.answer_spec.expected = int(task.answer_spec.expected) + 1
    check = verify_task_integrity(mutated)
    assert not check.passed, "Integrity verifier failed to catch off-by-one expected count!"


def test_mutation_response_verifier_catches_all_broken_predictions(tmp_path: Path):
    # Mutation 5: Deliberately broken model outputs across task types must never score 1.0
    t_bar = get_generator(TaskFamily.BAR_CHART).generate(tmp_path, seed=5, difficulty=Difficulty.EASY, question_type="tallest_bar")
    wrong_bar = [c for c in t_bar.answer_spec.choices if c != t_bar.answer_spec.expected][0]
    v_bar = verify_response(t_bar, ModelResponse(model_name="broken-model", raw_text=wrong_bar))
    assert not v_bar.is_correct and v_bar.score < 1.0

    t_cnt = get_generator(TaskFamily.VISUAL_COUNTING).generate(tmp_path, seed=7, difficulty=Difficulty.MEDIUM, question_type="exact_count")
    v_cnt = verify_response(t_cnt, ModelResponse(model_name="broken-model", raw_text=str(int(t_cnt.answer_spec.expected) + 1)))
    assert not v_cnt.is_correct and v_cnt.error_category == ErrorCategory.OFF_BY_ONE_COUNT

    t_tbl = get_generator(TaskFamily.STRUCTURED_TABLE).generate(tmp_path, seed=9, difficulty=Difficulty.HARD, question_type="column_sum")
    v_tbl = verify_response(t_tbl, ModelResponse(model_name="broken-model", raw_text=str(int(t_tbl.answer_spec.expected) + 100)))
    assert not v_tbl.is_correct
