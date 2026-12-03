from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw

from visual_task_factory.generators.base import BaseTaskGenerator, PALETTE
from visual_task_factory.generators.fonts import get_font
from visual_task_factory.schemas import (
    AnswerSpec,
    Difficulty,
    GradingMode,
    TaskFamily,
    VisualTask,
)


THEMES = [
    ("Quarterly Revenue by Region", "Region", "Revenue ($M)", ["North", "South", "East", "West", "Central", "EMEA", "APAC", "LATAM", "Nordics"]),
    ("Inference Throughput by Model", "Model", "Req / sec", ["Atlas", "Nova", "Pulse", "Vortex", "Prism", "Echo", "Helix", "Spark", "Titan"]),
    ("Monthly Cloud Spend by Team", "Team", "Cost ($K)", ["Core", "Data", "Infra", "Search", "Auth", "Billing", "MLOps", "Mobile", "Growth"]),
    ("Solar Yield by Station", "Station", "Output (MWh)", ["Alpha", "Beta", "Gamma", "Delta", "Epsilon", "Zeta", "Theta", "Kappa", "Sigma"]),
]


class BarChartGenerator(BaseTaskGenerator):
    family = TaskFamily.BAR_CHART
    supported_question_types = (
        "tallest_bar",
        "shortest_bar",
        "value_lookup",
        "difference",
        "count_above_threshold",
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
        title, x_label, y_label, cat_pool = rng.choice(THEMES)

        if difficulty == Difficulty.EASY:
            n_bars = rng.randint(4, 5)
            show_values = True
            y_min = 0
            step_pool = list(range(15, 96, 5))
            values = rng.sample(step_pool, n_bars)
        elif difficulty == Difficulty.MEDIUM:
            n_bars = rng.randint(6, 7)
            show_values = False
            y_min = 0
            values = rng.sample(range(12, 98, 2), n_bars)
        else:
            n_bars = rng.randint(7, 9)
            show_values = False
            y_min = rng.choice([20, 30, 40])
            base_vals = rng.sample(range(y_min + 8, y_min + 75), n_bars - 2)
            peak = max(base_vals) + rng.choice([3, 4, 5])
            near_peak = peak - rng.choice([2, 3])
            values = base_vals + [peak, near_peak]
            rng.shuffle(values)

        # Guarantee unique max and min so argmax/argmin are unambiguous
        max_val = max(values)
        if values.count(max_val) > 1:
            idx = values.index(max_val)
            values[idx] += 3
        min_val = min(values)
        if values.count(min_val) > 1:
            idx = values.index(min_val)
            values[idx] = max(y_min + 2, values[idx] - 3)

        categories = rng.sample(cat_pool, n_bars)
        # Ensure unique categories
        bars_data = list(zip(categories, values))
        palette_slice = [PALETTE[i % len(PALETTE)] for i in range(n_bars)]
        if difficulty == Difficulty.EASY:
            # Distinct colors on easy; uniform or mixed on harder
            colors = palette_slice
        else:
            single_color = rng.random() < 0.45
            if single_color:
                chosen = rng.choice(PALETTE)
                colors = [chosen] * n_bars
            else:
                colors = palette_slice

        # Render canvas
        width, height = 960, 600
        img = Image.new("RGB", (width, height), (250, 251, 253))
        draw = ImageDraw.Draw(img)

        plot_left, plot_top = 105, 88
        plot_right, plot_bottom = width - 48, height - 92
        plot_w = plot_right - plot_left
        plot_h = plot_bottom - plot_top

        max_data = max(values)
        y_max = int(math.ceil((max_data + 8) / 10.0) * 10)
        if y_max <= y_min:
            y_max = y_min + 20

        font_title = get_font(24, bold=True)
        font_axis = get_font(15, bold=True)
        font_tick = get_font(14)
        font_val = get_font(13, bold=True)

        # Title
        draw.text((plot_left, 26), title, fill=(17, 24, 39), font=font_title)
        sub_note = f"Scale: {y_min} to {y_max} ({y_label})"
        draw.text((plot_left, 56), sub_note, fill=(100, 116, 139), font=font_tick)

        # Y-axis gridlines & ticks
        n_ticks = 5
        for i in range(n_ticks + 1):
            frac = i / n_ticks
            val = y_min + frac * (y_max - y_min)
            y_px = int(round(plot_bottom - frac * plot_h))
            draw.line([(plot_left, y_px), (plot_right, y_px)], fill=(226, 232, 240), width=1)
            label = f"{int(round(val))}"
            tb = draw.textbbox((0, 0), label, font=font_tick)
            tw, th = tb[2] - tb[0], tb[3] - tb[1]
            draw.text((plot_left - tw - 12, y_px - th // 2 - 2), label, fill=(51, 65, 85), font=font_tick)

        # Axes
        draw.line([(plot_left, plot_top), (plot_left, plot_bottom)], fill=(51, 65, 85), width=2)
        draw.line([(plot_left, plot_bottom), (plot_right, plot_bottom)], fill=(51, 65, 85), width=2)

        # Draw bars
        slot_w = plot_w / n_bars
        bar_w = slot_w * 0.58
        bar_records = []

        for idx, ((cat, val), (color_name, rgb)) in enumerate(zip(bars_data, colors)):
            cx = plot_left + (idx + 0.5) * slot_w
            x0 = int(round(cx - bar_w / 2))
            x1 = int(round(cx + bar_w / 2))
            frac = (val - y_min) / (y_max - y_min)
            y0 = int(round(plot_bottom - frac * plot_h))
            y1 = plot_bottom

            draw.rectangle([x0, y0, x1, y1], fill=rgb, outline=(30, 41, 59), width=1)

            if show_values:
                v_str = str(val)
                tb = draw.textbbox((0, 0), v_str, font=font_val)
                tw, th = tb[2] - tb[0], tb[3] - tb[1]
                draw.text((cx - tw / 2, y0 - th - 6), v_str, fill=(15, 23, 42), font=font_val)

            # X-axis label
            tb = draw.textbbox((0, 0), cat, font=font_tick)
            tw = tb[2] - tb[0]
            draw.text((cx - tw / 2, plot_bottom + 12), cat, fill=(30, 41, 59), font=font_tick)

            bar_records.append(
                {
                    "category": cat,
                    "value": val,
                    "color": color_name,
                    "rgb": list(rgb),
                    "bbox": [x0, y0, x1, y1],
                }
            )

        # Axis titles
        tb_x = draw.textbbox((0, 0), x_label, font=font_axis)
        draw.text((plot_left + plot_w / 2 - (tb_x[2] - tb_x[0]) / 2, height - 38), x_label, fill=(30, 41, 59), font=font_axis)
        draw.text((18, plot_top - 26), y_label, fill=(30, 41, 59), font=font_axis)

        # Build Question & Ground Truth
        sorted_desc = sorted(bars_data, key=lambda kv: kv[1], reverse=True)
        sorted_asc = sorted(bars_data, key=lambda kv: kv[1])

        if q_type == "tallest_bar":
            target_cat, _ = sorted_desc[0]
            prompt = (
                f"Look at the bar chart titled '{title}'. "
                f"Which {x_label.lower()} has the tallest bar (highest value)? "
                "Respond with only the category name."
            )
            answer_spec = AnswerSpec(
                expected=target_cat,
                grading_mode=GradingMode.EXACT_NORMALIZED,
                choices=categories,
            )
            skills = ["chart_reading", "visual_comparison", "argmax"]
        elif q_type == "shortest_bar":
            target_cat, _ = sorted_asc[0]
            prompt = (
                f"Look at the bar chart titled '{title}'. "
                f"Which {x_label.lower()} has the shortest bar (lowest value)? "
                "Respond with only the category name."
            )
            answer_spec = AnswerSpec(
                expected=target_cat,
                grading_mode=GradingMode.EXACT_NORMALIZED,
                choices=categories,
            )
            skills = ["chart_reading", "visual_comparison", "argmin"]
        elif q_type == "value_lookup":
            target_cat, target_val = rng.choice(bars_data)
            tol = 0.0 if show_values else 2.5
            prompt = (
                f"Based on the bar chart titled '{title}', what is the numerical value for '{target_cat}'? "
                "Respond with only the number."
            )
            answer_spec = AnswerSpec(
                expected=target_val,
                grading_mode=GradingMode.NUMERIC_TOLERANCE,
                tolerance_abs=tol,
                unit=y_label,
            )
            skills = ["chart_reading", "axis_interpolation", "ocr"]
        elif q_type == "difference":
            (cat_a, val_a), (cat_b, val_b) = rng.sample(bars_data, 2)
            diff = abs(val_a - val_b)
            tol = 0.0 if show_values else 4.0
            prompt = (
                f"In the bar chart '{title}', what is the absolute difference in {y_label} between '{cat_a}' and '{cat_b}'? "
                "Respond with only the number."
            )
            answer_spec = AnswerSpec(
                expected=diff,
                grading_mode=GradingMode.NUMERIC_TOLERANCE,
                tolerance_abs=tol,
                unit=y_label,
            )
            skills = ["chart_reading", "axis_interpolation", "arithmetic"]
        else:  # count_above_threshold
            sorted_vals = sorted(values)
            mid_idx = len(sorted_vals) // 2
            threshold = int((sorted_vals[mid_idx - 1] + sorted_vals[mid_idx]) / 2)
            # Avoid exact ties with threshold so strictly greater is unambiguous
            while threshold in values:
                threshold += 1
            count = sum(1 for v in values if v > threshold)
            prompt = (
                f"In the bar chart '{title}', how many {x_label.lower()}s have a value strictly greater than {threshold}? "
                "Respond with only an integer."
            )
            answer_spec = AnswerSpec(
                expected=count,
                grading_mode=GradingMode.NUMERIC_TOLERANCE,
                tolerance_abs=0.0,
            )
            skills = ["chart_reading", "threshold_filtering", "counting"]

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
                "title": title,
                "x_label": x_label,
                "y_label": y_label,
                "y_min": y_min,
                "y_max": y_max,
                "show_values": show_values,
                "bars": bar_records,
                "plot_box": [plot_left, plot_top, plot_right, plot_bottom],
            },
            skills_tested=skills,
        )
