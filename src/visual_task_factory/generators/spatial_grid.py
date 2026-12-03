from __future__ import annotations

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

SHAPES = ["circle", "square", "triangle", "diamond", "star", "hexagon"]


class SpatialGridGenerator(BaseTaskGenerator):
    family = TaskFamily.SPATIAL_GRID
    supported_question_types = (
        "locate_object",
        "relative_direction",
        "count_color_shape",
        "manhattan_distance",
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
            grid_size = 3
            n_items = rng.randint(4, 5)
            color_pool = PALETTE[:4]
            shape_pool = SHAPES[:4]
        elif difficulty == Difficulty.MEDIUM:
            grid_size = 4
            n_items = rng.randint(7, 10)
            color_pool = PALETTE[:5]
            shape_pool = SHAPES[:5]
        else:
            grid_size = 5
            n_items = rng.randint(12, 17)
            color_pool = PALETTE[:6]
            shape_pool = SHAPES[:6]

        all_cells = [(r, c) for r in range(1, grid_size + 1) for c in range(1, grid_size + 1)]
        rng.shuffle(all_cells)

        placed: dict[tuple[int, int], dict] = {}

        if q_type in ("locate_object", "manhattan_distance"):
            # Ensure unique (color, shape) pairs for the query targets
            combos = [(cname, rgb, shp) for cname, rgb in color_pool for shp in shape_pool]
            rng.shuffle(combos)
            selected_cells = all_cells[:n_items]
            for cell, (cname, rgb, shp) in zip(selected_cells, combos):
                placed[cell] = {"row": cell[0], "col": cell[1], "color": cname, "rgb": list(rgb), "shape": shp}
        elif q_type == "relative_direction":
            # Guarantee anchor cell and neighbor cell are populated with unique (color, shape) combos
            combos = [(cname, rgb, shp) for cname, rgb in color_pool for shp in shape_pool]
            rng.shuffle(combos)
            ar = rng.randint(2, grid_size - 1) if grid_size >= 3 else 2
            ac = rng.randint(2, grid_size - 1) if grid_size >= 3 else 2
            direction_map = {
                "above": (-1, 0),
                "below": (1, 0),
                "to the left of": (0, -1),
                "to the right of": (0, 1),
            }
            dir_name = rng.choice(list(direction_map.keys()))
            dr, dc = direction_map[dir_name]
            nr, nc = ar + dr, ac + dc

            remaining = [c for c in all_cells if c not in ((ar, ac), (nr, nc))]
            rng.shuffle(remaining)
            chosen_cells = [(ar, ac), (nr, nc)] + remaining[: max(0, n_items - 2)]
            for cell, (cname, rgb, shp) in zip(chosen_cells, combos):
                placed[cell] = {"row": cell[0], "col": cell[1], "color": cname, "rgb": list(rgb), "shape": shp}
        else:  # count_color_shape (binding test with distractors)
            target_color_name, target_rgb = rng.choice(color_pool)
            target_shape = rng.choice(shape_pool)
            other_colors = [c for c in color_pool if c[0] != target_color_name]
            other_shapes = [s for s in shape_pool if s != target_shape]

            target_count = rng.randint(2, max(2, min(5, n_items // 2)))
            selected_cells = all_cells[:n_items]
            for i, cell in enumerate(selected_cells):
                if i < target_count:
                    cname, rgb, shp = target_color_name, target_rgb, target_shape
                elif i % 3 == 0:
                    # Same color, different shape distractor
                    cname, rgb = target_color_name, target_rgb
                    shp = rng.choice(other_shapes)
                elif i % 3 == 1:
                    # Different color, same shape distractor
                    cname, rgb = rng.choice(other_colors)
                    shp = target_shape
                else:
                    cname, rgb = rng.choice(other_colors)
                    shp = rng.choice(other_shapes)
                placed[cell] = {"row": cell[0], "col": cell[1], "color": cname, "rgb": list(rgb), "shape": shp}

        # Render grid image
        cell_px = 104 if grid_size <= 4 else 90
        margin_left, margin_top = 120, 115
        grid_px = cell_px * grid_size
        width = margin_left + grid_px + 60
        height = margin_top + grid_px + 55

        img = Image.new("RGB", (width, height), (250, 251, 253))
        draw = ImageDraw.Draw(img)

        font_title = get_font(22, bold=True)
        font_hdr = get_font(15, bold=True)
        font_sub = get_font(13)

        draw.text((40, 22), "Spatial Object Grid", fill=(17, 24, 39), font=font_title)
        draw.text((40, 50), f"{grid_size}x{grid_size} coordinate map (1-indexed Row, Col)", fill=(100, 116, 139), font=font_sub)

        # Draw cells and headers
        for r in range(1, grid_size + 1):
            y0 = margin_top + (r - 1) * cell_px
            lbl = f"Row {r}"
            tb = draw.textbbox((0, 0), lbl, font=font_hdr)
            draw.text((margin_left - (tb[2] - tb[0]) - 16, y0 + cell_px / 2 - (tb[3] - tb[1]) / 2), lbl, fill=(30, 41, 59), font=font_hdr)

        for c in range(1, grid_size + 1):
            x0 = margin_left + (c - 1) * cell_px
            lbl = f"Col {c}"
            tb = draw.textbbox((0, 0), lbl, font=font_hdr)
            draw.text((x0 + cell_px / 2 - (tb[2] - tb[0]) / 2, margin_top - 30), lbl, fill=(30, 41, 59), font=font_hdr)

        for r in range(1, grid_size + 1):
            for c in range(1, grid_size + 1):
                x0 = margin_left + (c - 1) * cell_px
                y0 = margin_top + (r - 1) * cell_px
                x1, y1 = x0 + cell_px, y0 + cell_px
                bg = (255, 255, 255) if (r + c) % 2 == 0 else (245, 247, 250)
                draw.rectangle([x0, y0, x1, y1], fill=bg, outline=(148, 163, 184), width=2)
                if (r, c) in placed:
                    item = placed[(r, c)]
                    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                    shape_sz = cell_px * 0.56
                    draw_shape(draw, item["shape"], cx, cy, shape_sz, fill=tuple(item["rgb"]))
                    item["bbox"] = [int(cx - shape_sz / 2), int(cy - shape_sz / 2), int(cx + shape_sz / 2), int(cy + shape_sz / 2)]

        # Build prompt & answer_spec
        items_list = list(placed.values())
        if q_type == "locate_object":
            target = items_list[0]
            prompt = (
                f"In the {grid_size}x{grid_size} spatial grid (rows 1..{grid_size} top-to-bottom, "
                f"cols 1..{grid_size} left-to-right), what is the (row, col) coordinate of the "
                f"{target['color']} {target['shape']}? Respond in the format '(row, col)'."
            )
            answer_spec = AnswerSpec(
                expected=f"({target['row']}, {target['col']})",
                grading_mode=GradingMode.COORDINATE_PAIR,
            )
            skills = ["spatial_grounding", "coordinate_reading", "color_shape_binding"]
        elif q_type == "relative_direction":
            anchor = placed[(ar, ac)]
            neighbor = placed[(nr, nc)]
            expected = f"{neighbor['color']} {neighbor['shape']}"
            prompt = (
                f"In the spatial grid, what colored shape is directly {dir_name} the "
                f"{anchor['color']} {anchor['shape']}? Respond as '<color> <shape>' (e.g., 'blue circle')."
            )
            answer_spec = AnswerSpec(
                expected=expected,
                grading_mode=GradingMode.EXACT_NORMALIZED,
                aliases=[f"{neighbor['shape']} {neighbor['color']}"],
            )
            skills = ["relative_spatial_reasoning", "color_shape_binding", "neighborhood_lookup"]
        elif q_type == "count_color_shape":
            prompt = (
                f"In the spatial grid, how many objects are BOTH {target_color_name} AND a {target_shape}? "
                "Respond with only an integer."
            )
            answer_spec = AnswerSpec(
                expected=target_count,
                grading_mode=GradingMode.NUMERIC_TOLERANCE,
                tolerance_abs=0.0,
            )
            skills = ["color_shape_binding", "visual_search", "counting"]
        else:  # manhattan_distance
            a, b = items_list[0], items_list[1]
            dist = abs(a["row"] - b["row"]) + abs(a["col"] - b["col"])
            prompt = (
                f"In the spatial grid, what is the Manhattan distance (|r1 - r2| + |c1 - c2|) "
                f"between the {a['color']} {a['shape']} and the {b['color']} {b['shape']}? "
                "Respond with only an integer."
            )
            answer_spec = AnswerSpec(
                expected=dist,
                grading_mode=GradingMode.NUMERIC_TOLERANCE,
                tolerance_abs=0.0,
            )
            skills = ["spatial_grounding", "multi_object_localization", "arithmetic"]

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
                "grid_size": grid_size,
                "items": items_list,
                "grid_origin": [margin_left, margin_top],
                "cell_px": cell_px,
            },
            skills_tested=skills,
        )
