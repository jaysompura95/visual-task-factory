from __future__ import annotations

from visual_task_factory.generators.bar_chart import BarChartGenerator
from visual_task_factory.generators.base import BaseTaskGenerator
from visual_task_factory.generators.line_chart import LineChartGenerator
from visual_task_factory.generators.spatial_grid import SpatialGridGenerator
from visual_task_factory.generators.structured_table import StructuredTableGenerator
from visual_task_factory.generators.visual_counting import VisualCountingGenerator
from visual_task_factory.schemas import TaskFamily


GENERATOR_REGISTRY: dict[TaskFamily, BaseTaskGenerator] = {
    TaskFamily.BAR_CHART: BarChartGenerator(),
    TaskFamily.LINE_CHART: LineChartGenerator(),
    TaskFamily.SPATIAL_GRID: SpatialGridGenerator(),
    TaskFamily.STRUCTURED_TABLE: StructuredTableGenerator(),
    TaskFamily.VISUAL_COUNTING: VisualCountingGenerator(),
}


def get_generator(family: TaskFamily | str) -> BaseTaskGenerator:
    key = TaskFamily(family) if isinstance(family, str) else family
    return GENERATOR_REGISTRY[key]


def list_generators() -> list[dict]:
    return [
        {
            "family": gen.family.value,
            "question_types": list(gen.supported_question_types),
        }
        for gen in GENERATOR_REGISTRY.values()
    ]
