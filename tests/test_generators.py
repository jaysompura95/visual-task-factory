from pathlib import Path
import pytest

from visual_task_factory.generators.registry import GENERATOR_REGISTRY
from visual_task_factory.schemas import Difficulty
from visual_task_factory.verifiers.integrity import verify_task_integrity


@pytest.mark.parametrize("family", list(GENERATOR_REGISTRY.keys()))
@pytest.mark.parametrize("difficulty", [Difficulty.EASY, Difficulty.MEDIUM, Difficulty.HARD])
def test_all_generators_and_question_types_pass_integrity(tmp_path: Path, family, difficulty):
    gen = GENERATOR_REGISTRY[family]
    for idx, q_type in enumerate(gen.supported_question_types):
        task = gen.generate(output_dir=tmp_path, seed=10 + idx, difficulty=difficulty, question_type=q_type)
        assert Path(task.image_path).exists()
        check = verify_task_integrity(task)
        assert check.passed, f"{family.value}/{difficulty.value}/{q_type} failed integrity: {check.details}"


def test_generation_is_deterministic(tmp_path: Path):
    gen = GENERATOR_REGISTRY[next(iter(GENERATOR_REGISTRY.keys()))]
    t1 = gen.generate(output_dir=tmp_path / "a", seed=77, difficulty=Difficulty.MEDIUM, question_type="tallest_bar")
    t2 = gen.generate(output_dir=tmp_path / "b", seed=77, difficulty=Difficulty.MEDIUM, question_type="tallest_bar")
    assert t1.task_id == t2.task_id
    assert t1.prompt == t2.prompt
    assert t1.answer_spec == t2.answer_spec
    assert t1.scene_spec == t2.scene_spec
