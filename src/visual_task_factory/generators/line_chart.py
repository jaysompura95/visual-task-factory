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


LINE_THEMES = [
    ("Monthly Accuracy Trend", "Month", "Accuracy (%)", ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep"]),
    ("Daily Latency Over Week", "Day", "Latency (ms)", ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]),
    ("Sensor Temperature Log", "Hour", "Temp (C)", ["08:00", "10:00", "12:00", "14:00", "16:00", "18:00", "20:00", "22:00"]),
]


class LineChartGenerator(BaseTaskGenerator):
    family = TaskFamily.LINE_CHART
    supported_question_types = (
        "peak_point",
        "series_comparison",
        "trend_direction",
        "crossover_count",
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
        title, x_label, y_label, x_pool = rng.choice(LINE_THEMES)

        if difficulty == Difficulty.EASY:
            n_points = min(5, len(x_pool))
            n_series = 1 if q_type in ("peak_point", "trend_direction") else 2
        elif difficulty == Difficulty.MEDIUM:
            n_points = min(6, len(x_pool))
            n_series = 2
        else:
            n_points = min(len(x_pool), 8)
            n_series = 2 if q_type == "crossover_count" else 3

        x_labels = x_pool[:n_points]
        series_names = ["Model A", "Model B", "Model C"][:n_series]
        series_colors = [PALETTE[0], PALETTE[1], PALETTE[2]][:n_series]

        # Build series values tailored to keep ground truth crisp and unambiguous
        series_values: dict[str, list[int]] = {}
        if q_type == "trend_direction":
            increasing = rng.choice([True, False])
            vals = []
            cur = rng.randint(15, 25) if increasing else rng.randint(70, 88)
            for _ in range(n_points):
                vals.append(cur)
                step = rng.randint(6, 13)
                if difficulty == Difficulty.HARD and rng.random() < 0.25 and len(vals) > 1:
                    # Slight dip/bump while keeping net trend clear
                    cur += (-2 if increasing else 2)
                else:
                    cur += (step if increasing else -step)
                cur = max(5, min(95, cur))
            # Guarantee strict overall direction
            if increasing and vals[-1] <= vals[0] + 15:
                vals[-1] = min(98, vals[0] + 25)
            if (not increasing) and vals[-1] >= vals[0] - 15:
                vals[-1] = max(5, vals[0] - 25)
            series_values[series_names[0]] = vals
            for extra in series_names[1:]:
                series_values[extra] = [rng.randint(20, 85) for _ in range(n_points)]
        elif q_type == "crossover_count":
            # Construct two series with known exact number of crossings (0, 1, 2, or 3)
            target_crossings = rng.choice([1, 2] if difficulty != Difficulty.HARD else [1, 2, 3])
            s0, s1 = [], []
            sign = rng.choice([-1, 1])
            # Pick segment indices where crossings happen
            possible_segs = list(range(n_points - 1))
            cross_segs = set(rng.sample(possible_segs, min(target_crossings, len(possible_segs))))
            for i in range(n_points):
                mid = rng.randint(35, 65)
                gap = rng.randint(8, 16)
                s0.append(mid + sign * gap)
                s1.append(mid - sign * gap)
                if i in cross_segs:
                    sign *= -1
            series_values[series_names[0]] = s0
            series_values[series_names[1]] = s1
        else:
            for sname in series_names:
                vals = [rng.randint(18, 90) for _ in range(n_points)]
                # Guarantee unique peak for primary series
                max_v = max(vals)
                if vals.count(max_v) > 1:
                    idx = vals.index(max_v)
                    vals[idx] += 5
                series_values[sname] = vals

        # Ensure series comparison point has clear margin >= 6
        if q_type == "series_comparison":
            comp_idx = rng.randrange(n_points)
            v0 = series_values[series_names[0]][comp_idx]
            v1 = series_values[series_names[1]][comp_idx]
            if abs(v0 - v1) < 6:
                if v0 >= v1:
                    series_values[series_names[0]][comp_idx] = min(98, v0 + 8)
                else:
                    series_values[series_names[1]][comp_idx] = min(98, v1 + 8)
        else:
            comp_idx = 0

        # Render image
        width, height = 960, 600
        img = Image.new("RGB", (width, height), (250, 251, 253))
        draw = ImageDraw.Draw(img)

        plot_left, plot_top = 100, 96
        plot_right, plot_bottom = width - 50, height - 92
        plot_w = plot_right - plot_left
        plot_h = plot_bottom - plot_top

        all_vals = [v for vals in series_values.values() for v in vals]
        y_min = 0
        y_max = int(math.ceil((max(all_vals) + 10) / 10.0) * 10)

        font_title = get_font(24, bold=True)
        font_axis = get_font(15, bold=True)
        font_tick = get_font(14)

        draw.text((plot_left, 24), title, fill=(17, 24, 39), font=font_title)

        # Legend
        lx = plot_left
        for sname, (_, rgb) in zip(series_names, series_colors):
            draw.line([(lx, 68), (lx + 24, 68)], fill=rgb, width=4)
            draw.ellipse((lx + 8, 64, lx + 16, 72), fill=rgb)
            draw.text((lx + 32, 58), sname, fill=(30, 41, 59), font=font_tick)
            lx += 135

        # Gridlines
        for i in range(6):
            frac = i / 5.0
            val = y_min + frac * (y_max - y_min)
            y_px = int(round(plot_bottom - frac * plot_h))
            draw.line([(plot_left, y_px), (plot_right, y_px)], fill=(226, 232, 240), width=1)
            lbl = str(int(round(val)))
            tb = draw.textbbox((0, 0), lbl, font=font_tick)
            draw.text((plot_left - (tb[2] - tb[0]) - 12, y_px - 8), lbl, fill=(51, 65, 85), font=font_tick)

        draw.line([(plot_left, plot_top), (plot_left, plot_bottom)], fill=(51, 65, 85), width=2)
        draw.line([(plot_left, plot_bottom), (plot_right, plot_bottom)], fill=(51, 65, 85), width=2)

        # Vertical ticks & X labels
        x_coords = []
        for idx, x_lbl in enumerate(x_labels):
            x_px = int(round(plot_left + (idx / max(1, n_points - 1)) * (plot_w - 40) + 20))
            x_coords.append(x_px)
            draw.line([(x_px, plot_top), (x_px, plot_bottom)], fill=(241, 245, 249), width=1)
            tb = draw.textbbox((0, 0), x_lbl, font=font_tick)
            draw.text((x_px - (tb[2] - tb[0]) / 2, plot_bottom + 12), x_lbl, fill=(30, 41, 59), font=font_tick)

        # Plot series
        points_px: dict[str, list[list[int]]] = {}
        for sname, (_, rgb) in zip(series_names, series_colors):
            vals = series_values[sname]
            pts = []
            for x_px, val in zip(x_coords, vals):
                frac = (val - y_min) / (y_max - y_min)
                y_px = int(round(plot_bottom - frac * plot_h))
                pts.append((x_px, y_px))
            draw.line(pts, fill=rgb, width=4)
            for (px, py) in pts:
                draw.ellipse((px - 5, py - 5, px + 5, py + 5), fill=rgb, outline=(255, 255, 255), width=2)
            points_px[sname] = [[px, py] for px, py in pts]

        draw.text((18, plot_top - 26), y_label, fill=(30, 41, 59), font=font_axis)
        tb_x = draw.textbbox((0, 0), x_label, font=font_axis)
        draw.text((plot_left + plot_w / 2 - (tb_x[2] - tb_x[0]) / 2, height - 38), x_label, fill=(30, 41, 59), font=font_axis)

        # Compute exact ground truth
        if q_type == "peak_point":
            target_series = series_names[0]
            vals = series_values[target_series]
            peak_idx = max(range(len(vals)), key=lambda i: vals[i])
            expected = x_labels[peak_idx]
            prompt = (
                f"In the line chart '{title}', at which {x_label.lower()} does '{target_series}' reach its highest peak? "
                "Respond with only the x-axis label."
            )
            answer_spec = AnswerSpec(expected=expected, grading_mode=GradingMode.EXACT_NORMALIZED, choices=x_labels)
            skills = ["line_tracking", "visual_comparison", "argmax"]
        elif q_type == "series_comparison":
            x_at = x_labels[comp_idx]
            winner = max(series_names, key=lambda s: series_values[s][comp_idx])
            prompt = (
                f"In the line chart '{title}', which series has the highest value at {x_label} = '{x_at}'? "
                "Respond with only the series name (e.g., Model A)."
            )
            answer_spec = AnswerSpec(expected=winner, grading_mode=GradingMode.EXACT_NORMALIZED, choices=series_names)
            skills = ["legend_grounding", "line_tracking", "vertical_alignment"]
        elif q_type == "trend_direction":
            target_series = series_names[0]
            vals = series_values[target_series]
            direction = "increasing" if vals[-1] > vals[0] else "decreasing"
            prompt = (
                f"In the line chart '{title}', what is the overall trend of '{target_series}' from {x_labels[0]} to {x_labels[-1]}? "
                "Answer with 'increasing' or 'decreasing'."
            )
            answer_spec = AnswerSpec(
                expected=direction,
                grading_mode=GradingMode.EXACT_NORMALIZED,
                aliases=["upward", "rising"] if direction == "increasing" else ["downward", "falling"],
                choices=["increasing", "decreasing"],
            )
            skills = ["trend_analysis", "line_tracking"]
        else:  # crossover_count
            s0 = series_values[series_names[0]]
            s1 = series_values[series_names[1]]
            crossings = 0
            for i in range(len(s0) - 1):
                d0 = s0[i] - s1[i]
                d1 = s0[i + 1] - s1[i + 1]
                if d0 * d1 < 0:
                    crossings += 1
            prompt = (
                f"In the line chart '{title}', how many times do '{series_names[0]}' and '{series_names[1]}' cross each other? "
                "Respond with only an integer."
            )
            answer_spec = AnswerSpec(expected=crossings, grading_mode=GradingMode.NUMERIC_TOLERANCE, tolerance_abs=0.0)
            skills = ["intersection_detection", "line_tracking", "counting"]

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
                "x_labels": x_labels,
                "series_values": series_values,
                "series_colors": {name: col for name, (col, _) in zip(series_names, series_colors)},
                "points_px": points_px,
            },
            skills_tested=skills,
        )
