from __future__ import annotations

import hashlib
import math
import random
from abc import ABC, abstractmethod
from pathlib import Path
from PIL import ImageDraw

from visual_task_factory.schemas import Difficulty, TaskFamily, VisualTask


PALETTE = [
    ("blue", (37, 99, 235)),
    ("red", (220, 38, 38)),
    ("green", (22, 163, 74)),
    ("orange", (234, 88, 12)),
    ("purple", (147, 51, 234)),
    ("teal", (13, 148, 136)),
    ("amber", (217, 119, 6)),
    ("pink", (219, 39, 119)),
]


def draw_regular_polygon(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    radius: float,
    sides: int,
    fill: tuple[int, int, int],
    outline: tuple[int, int, int] = (20, 24, 31),
    rotation_deg: float = -90.0,
    width: int = 2,
) -> None:
    pts = []
    for i in range(sides):
        angle = math.radians(rotation_deg + (360.0 * i / sides))
        pts.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    draw.polygon(pts, fill=fill, outline=outline, width=width)


def draw_star(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    outer_r: float,
    inner_r: float,
    fill: tuple[int, int, int],
    outline: tuple[int, int, int] = (20, 24, 31),
    points: int = 5,
    width: int = 2,
) -> None:
    pts = []
    for i in range(points * 2):
        r = outer_r if i % 2 == 0 else inner_r
        angle = math.radians(-90.0 + (180.0 * i / points))
        pts.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    draw.polygon(pts, fill=fill, outline=outline, width=width)


def draw_shape(
    draw: ImageDraw.ImageDraw,
    shape: str,
    cx: float,
    cy: float,
    size: float,
    fill: tuple[int, int, int],
    outline: tuple[int, int, int] = (20, 24, 31),
    width: int = 2,
) -> None:
    r = size / 2.0
    if shape == "circle":
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill, outline=outline, width=width)
    elif shape == "square":
        s = r * 0.88
        draw.rectangle((cx - s, cy - s, cx + s, cy + s), fill=fill, outline=outline, width=width)
    elif shape == "triangle":
        draw_regular_polygon(draw, cx, cy + r * 0.12, r * 1.02, 3, fill=fill, outline=outline, rotation_deg=-90.0, width=width)
    elif shape == "diamond":
        draw_regular_polygon(draw, cx, cy, r * 0.98, 4, fill=fill, outline=outline, rotation_deg=-90.0, width=width)
    elif shape == "star":
        draw_star(draw, cx, cy, r * 1.05, r * 0.45, fill=fill, outline=outline, width=width)
    elif shape == "hexagon":
        draw_regular_polygon(draw, cx, cy, r * 0.95, 6, fill=fill, outline=outline, rotation_deg=0.0, width=width)
    else:
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill, outline=outline, width=width)


class BaseTaskGenerator(ABC):
    family: TaskFamily
    supported_question_types: tuple[str, ...]

    def make_task_id(self, seed: int, difficulty: Difficulty, question_type: str) -> str:
        digest = hashlib.sha1(f"{self.family.value}:{difficulty.value}:{question_type}:{seed}".encode()).hexdigest()[:8]
        return f"{self.family.value}_{difficulty.value}_{question_type}_{seed}_{digest}"

    def make_rng(self, seed: int, difficulty: Difficulty, question_type: str) -> random.Random:
        combined = f"{self.family.value}:{difficulty.value}:{question_type}:{seed}"
        derived_seed = int(hashlib.sha256(combined.encode()).hexdigest()[:16], 16)
        return random.Random(derived_seed)

    @abstractmethod
    def generate(
        self,
        output_dir: Path,
        seed: int = 0,
        difficulty: Difficulty = Difficulty.MEDIUM,
        question_type: str | None = None,
    ) -> VisualTask:
        """Render an image and construct a VisualTask with ground-truth AnswerSpec."""
