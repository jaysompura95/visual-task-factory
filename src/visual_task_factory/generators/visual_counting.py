from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw

from visual_task_factory.generators.base import BaseTaskGenerator, PALETTE, draw_shape
from visual_task_factory.generators.fonts import get_font
from visual_task_factory.schemas import (
    AnswerSpec,
    Difficulty,
    GradingMode,
    TaskFamily,
    VisualTask,
)

COUNT_SHAPES = ["circle", "square", "triangle", "diamond", "star"]


class VisualCountingGenerator(BaseTaskGenerator):
    family = TaskFamily.VISUAL_COUNTING
    supported_question_types = (
        "exact_count",
        "filtered_count",
        "majority_color",
        "largest_object_color",
    )

    def generate(
        self,
        output_dir: Path,
        seed: int = 0,
        difficulty: Difficulty = Difficulty.MEDIUM,
        question_type: str | None = None,
    ) -> VisualTask:
        q_type = question_type or self.supported_question_types[seed % len(self.supported_question_types)]
        if q_type not in self.supported_question_types:
            raise ValueError(f"Unsupported question_type '{q_type}' for {self.family.value}")

        rng = self.make_rng(seed, difficulty, q_type)

        if difficulty == Difficulty.EASY:
            n_objects = rng.randint(5, 8)
            color_pool = PALETTE[:3]
            shape_pool = COUNT_SHAPES[:3]
            min_gap = 22
            size_range = (44, 56)
        elif difficulty == Difficulty.MEDIUM:
            n_objects = rng.randint(10, 15)
            color_pool = PALETTE[:4]
            shape_pool = COUNT_SHAPES[:4]
            min_gap = 12
            size_range = (36, 60)
        else:
            n_objects = rng.randint(17, 25)
            color_pool = PALETTE[:5]
            shape_pool = COUNT_SHAPES[:5]
            min_gap = 4
            size_range = (28, 72)

        width, height = 880, 620
        box_left, box_top, box_right, box_bottom = 44, 86, width - 44, height - 38

        # Prepare object specs first so ground truth invariants hold
        obj_specs: list[dict] = []
        if q_type == "filtered_count":
            t_color_name, t_rgb = rng.choice(color_pool)
            t_shape = rng.choice(shape_pool)
            other_colors = [c for c in color_pool if c[0] != t_color_name]
            other_shapes = [s for s in shape_pool if s != t_shape]
            target_n = rng.randint(2, max(3, n_objects // 3))
            for i in range(n_objects):
                if i < target_n:
                    cname, rgb, shp = t_color_name, t_rgb, t_shape
                elif i % 3 == 0:
                    cname, rgb = t_color_name, t_rgb
                    shp = rng.choice(other_shapes)
                elif i % 3 == 1:
                    cname, rgb = rng.choice(other_colors)
                    shp = t_shape
                else:
                    cname, rgb = rng.choice(other_colors)
                    shp = rng.choice(other_shapes)
                obj_specs.append({"color": cname, "rgb": list(rgb), "shape": shp, "size": rng.randint(*size_range)})
        elif q_type == "majority_color":
            maj_color_name, maj_rgb = rng.choice(color_pool)
            other_colors = [c for c in color_pool if c[0] != maj_color_name]
            maj_count = max(4, int(math.ceil(n_objects * 0.45)))
            for i in range(n_objects):
                if i < maj_count:
                    cname, rgb = maj_color_name, maj_rgb
                else:
                    cname, rgb = other_colors[(i - maj_count) % len(other_colors)]
                obj_specs.append(
                    {"color": cname, "rgb": list(rgb), "shape": rng.choice(shape_pool), "size": rng.randint(*size_range)}
                )
        elif q_type == "largest_object_color":
            # Ensure a clearly largest object (at least +18px larger than second largest)
            small_range = (28, 48)
            large_sz = 84
            winner_color_name, winner_rgb = rng.choice(color_pool)
            other_colors = [c for c in color_pool if c[0] != winner_color_name]
            obj_specs.append(
                {"color": winner_color_name, "rgb": list(winner_rgb), "shape": rng.choice(shape_pool), "size": large_sz}
            )
            for _ in range(n_objects - 1):
                cname, rgb = rng.choice(other_colors)
                obj_specs.append(
                    {"color": cname, "rgb": list(rgb), "shape": rng.choice(shape_pool), "size": rng.randint(*small_range)}
                )
        else:  # exact_count
            for _ in range(n_objects):
                cname, rgb = rng.choice(color_pool)
                obj_specs.append(
                    {"color": cname, "rgb": list(rgb), "shape": rng.choice(shape_pool), "size": rng.randint(*size_range)}
                )

        rng.shuffle(obj_specs)

        # Non-overlapping placement with rejection sampling
        placed_objects: list[dict] = []
        for spec in obj_specs:
            sz = spec["size"]
            r = sz / 2.0
            placed = False
            for _ in range(400):
                cx = rng.uniform(box_left + r + 8, box_right - r - 8)
                cy = rng.uniform(box_top + r + 8, box_bottom - r - 8)
                ok = True
                for prev in placed_objects:
                    dist = math.hypot(cx - prev["cx"], cy - prev["cy"])
                    if dist < (r + prev["size"] / 2.0 + min_gap):
                        ok = False
                        break
                if ok:
                    placed_objects.append(
                        {
                            **spec,
                            "cx": round(cx, 1),
                            "cy": round(cy, 1),
                            "bbox": [int(cx - r), int(cy - r), int(cx + r), int(cy + r)],
                        }
                    )
                    placed = True
                    break
            if not placed:
                # Shrink slightly and retry with minimal gap so object count remains exact
                sz = max(24, int(sz * 0.78))
                r = sz / 2.0
                for _ in range(400):
                    cx = rng.uniform(box_left + r + 6, box_right - r - 6)
                    cy = rng.uniform(box_top + r + 6, box_bottom - r - 6)
                    if all(math.hypot(cx - p["cx"], cy - p["cy"]) >= (r + p["size"] / 2.0 + 2) for p in placed_objects):
                        placed_objects.append(
                            {
                                **spec,
                                "size": sz,
                                "cx": round(cx, 1),
                                "cy": round(cy, 1),
                                "bbox": [int(cx - r), int(cy - r), int(cx + r), int(cy + r)],
                            }
                        )
                        placed = True
                        break
            if not placed:
                # Last resort deterministic grid fallback slot would only trigger if canvas packed; ensure count invariant
                continue

        # Render canvas
        img = Image.new("RGB", (width, height), (250, 251, 253))
        draw = ImageDraw.Draw(img)

        font_title = get_font(22, bold=True)
        font_sub = get_font(13)

        draw.text((44, 22), "Visual Object Field", fill=(17, 24, 39), font=font_title)
        draw.text((44, 50), "Count and inspect geometric objects by color, shape, and scale", fill=(100, 116, 139), font=font_sub)
        draw.rectangle([box_left, box_top, box_right, box_bottom], fill=(255, 255, 255), outline=(203, 213, 225), width=2)

        for obj in placed_objects:
            draw_shape(draw, obj["shape"], obj["cx"], obj["cy"], obj["size"], fill=tuple(obj["rgb"]))

        actual_n = len(placed_objects)
        if q_type == "exact_count":
            prompt = "How many total geometric objects are inside the white frame? Respond with only an integer."
            answer_spec = AnswerSpec(expected=actual_n, grading_mode=GradingMode.NUMERIC_TOLERANCE, tolerance_abs=0.0)
            skills = ["dense_counting", "object_detection", "subitizing"]
        elif q_type == "filtered_count":
            actual_filtered = sum(1 for o in placed_objects if o["color"] == t_color_name and o["shape"] == t_shape)
            prompt = (
                f"How many objects inside the white frame are BOTH {t_color_name} AND a {t_shape}? "
                "Respond with only an integer."
            )
            answer_spec = AnswerSpec(expected=actual_filtered, grading_mode=GradingMode.NUMERIC_TOLERANCE, tolerance_abs=0.0)
            skills = ["color_shape_binding", "selective_counting", "distractor_suppression"]
        elif q_type == "majority_color":
            counts: dict[str, int] = {}
            for o in placed_objects:
                counts[o["color"]] = counts.get(o["color"], 0) + 1
            winner = max(counts.keys(), key=lambda c: counts[c])
            prompt = "Which color appears most frequently among the objects in the frame? Respond with only the color name."
            answer_spec = AnswerSpec(
                expected=winner,
                grading_mode=GradingMode.EXACT_NORMALIZED,
                choices=list(counts.keys()),
            )
            skills = ["color_histogram_estimation", "relative_counting"]
        else:  # largest_object_color
            largest = max(placed_objects, key=lambda o: o["size"])
            prompt = "What is the color of the single largest object in the frame? Respond with only the color name."
            answer_spec = AnswerSpec(
                expected=largest["color"],
                grading_mode=GradingMode.EXACT_NORMALIZED,
                choices=[c[0] for c in color_pool],
            )
            skills = ["scale_comparison", "visual_salience", "color_identification"]

        task_id = self.make_task_id(seed, difficulty, q_type)
        output_dir.mkdir(parents=True, exist_ok=True)
        img_path = output_dir / f"{task_id}.png"
        img.save(img_path, format="PNG")

        return VisualTask(
            task_id=task_id,
            family=self.family,
            question_type=q_type,
            difficulty=difficulty,
            seed=seed,
            prompt=prompt,
            image_path=img_path.as_posix(),
            image_width=width,
            image_height=height,
            answer_spec=answer_spec,
            scene_spec={
                "frame": [box_left, box_top, box_right, box_bottom],
                "objects": placed_objects,
            },
            skills_tested=skills,
        )
