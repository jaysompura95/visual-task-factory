from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw

from visual_task_factory.generators.base import BaseTaskGenerator
from visual_task_factory.generators.fonts import get_font
from visual_task_factory.schemas import (
    AnswerSpec,
    Difficulty,
    GradingMode,
    TaskFamily,
    VisualTask,
)


ITEMS_POOL = [
    "Widget Alpha", "Sensor Node", "GPU Tray", "Edge Router", "Battery Pack",
    "Optic Cable", "Compute Blade", "Relay Switch", "Thermal Fan", "SSD Array",
]


class StructuredTableGenerator(BaseTaskGenerator):
    family = TaskFamily.STRUCTURED_TABLE
    supported_question_types = (
        "cell_lookup",
        "max_column_item",
        "column_sum",
        "row_arithmetic",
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
            n_rows = 4
            font_sz = 16
        elif difficulty == Difficulty.MEDIUM:
            n_rows = 6
            font_sz = 15
        else:
            n_rows = 8
            font_sz = 13

        selected_items = rng.sample(ITEMS_POOL, n_rows)
        rows = []
        used_prices = set()
        used_totals = set()
        for item in selected_items:
            qty = rng.randint(2, 15)
            unit_price = rng.randint(12, 95)
            while unit_price in used_prices:
                unit_price += 1
            used_prices.add(unit_price)
            discount = rng.choice([0, 5, 10, 15]) if difficulty != Difficulty.EASY else 0
            line_total = qty * unit_price - discount
            while line_total in used_totals:
                qty += 1
                line_total = qty * unit_price - discount
            used_totals.add(line_total)
            rows.append(
                {
                    "Item": item,
                    "Qty": qty,
                    "Unit Price ($)": unit_price,
                    "Discount ($)": discount,
                    "Net Total ($)": line_total,
                }
            )

        columns = ["Item", "Qty", "Unit Price ($)", "Discount ($)", "Net Total ($)"]
        if difficulty == Difficulty.EASY:
            columns = ["Item", "Qty", "Unit Price ($)", "Net Total ($)"]

        # Render crisp table image
        col_widths = [230, 100, 165, 155, 165] if len(columns) == 5 else [260, 120, 190, 190]
        row_h = 46 if difficulty != Difficulty.HARD else 40
        pad_x, pad_y = 48, 92
        table_w = sum(col_widths)
        table_h = row_h * (n_rows + 1)
        width = table_w + pad_x * 2
        height = table_h + pad_y + 58

        img = Image.new("RGB", (width, height), (250, 251, 253))
        draw = ImageDraw.Draw(img)

        font_title = get_font(22, bold=True)
        font_hdr = get_font(font_sz, bold=True)
        font_cell = get_font(font_sz, mono=False)
        font_num = get_font(font_sz, mono=True)
        font_sub = get_font(13)

        draw.text((pad_x, 22), "Hardware Procurement Ledger", fill=(17, 24, 39), font=font_title)
        draw.text((pad_x, 52), f"Batch #{1000 + (seed % 900)}  •  All currency amounts in USD", fill=(100, 116, 139), font=font_sub)

        # Header row
        cx = pad_x
        draw.rectangle([pad_x, pad_y, pad_x + table_w, pad_y + row_h], fill=(30, 41, 59))
        for col_name, cw in zip(columns, col_widths):
            draw.text((cx + 14, pad_y + row_h / 2 - 9), col_name, fill=(248, 250, 252), font=font_hdr)
            cx += cw

        # Data rows
        for r_idx, row in enumerate(rows):
            y0 = pad_y + (r_idx + 1) * row_h
            y1 = y0 + row_h
            bg = (255, 255, 255) if r_idx % 2 == 0 else (241, 245, 249)
            draw.rectangle([pad_x, y0, pad_x + table_w, y1], fill=bg, outline=(203, 213, 225), width=1)
            cx = pad_x
            for c_idx, (col_name, cw) in enumerate(zip(columns, col_widths)):
                val_str = str(row[col_name])
                fnt = font_cell if c_idx == 0 else font_num
                if c_idx == 0:
                    draw.text((cx + 14, y0 + row_h / 2 - 8), val_str, fill=(15, 23, 42), font=fnt)
                else:
                    tb = draw.textbbox((0, 0), val_str, font=fnt)
                    draw.text((cx + cw - (tb[2] - tb[0]) - 18, y0 + row_h / 2 - 8), val_str, fill=(15, 23, 42), font=fnt)
                draw.line([(cx, y0), (cx, y1)], fill=(203, 213, 225), width=1)
                cx += cw

        draw.rectangle([pad_x, pad_y, pad_x + table_w, pad_y + table_h], outline=(51, 65, 85), width=2)

        # Build Question & Ground Truth
        if q_type == "cell_lookup":
            target_row = rng.choice(rows)
            target_col = rng.choice([c for c in columns if c != "Item"])
            expected = target_row[target_col]
            prompt = (
                f"Look at the 'Hardware Procurement Ledger' table. "
                f"What is the '{target_col}' value for '{target_row['Item']}'? "
                "Respond with only the integer."
            )
            answer_spec = AnswerSpec(expected=expected, grading_mode=GradingMode.NUMERIC_TOLERANCE, tolerance_abs=0.0)
            skills = ["table_ocr", "row_column_alignment", "cell_lookup"]
        elif q_type == "max_column_item":
            target_col = rng.choice(["Unit Price ($)", "Net Total ($)"])
            winner = max(rows, key=lambda r: r[target_col])
            prompt = (
                f"In the 'Hardware Procurement Ledger' table, which Item has the highest '{target_col}'? "
                "Respond with only the Item name."
            )
            answer_spec = AnswerSpec(
                expected=winner["Item"],
                grading_mode=GradingMode.EXACT_NORMALIZED,
                choices=[r["Item"] for r in rows],
            )
            skills = ["table_ocr", "column_scanning", "argmax"]
        elif q_type == "column_sum":
            target_col = rng.choice(["Qty", "Net Total ($)"])
            total = sum(r[target_col] for r in rows)
            prompt = (
                f"In the 'Hardware Procurement Ledger' table, what is the total sum of the '{target_col}' column "
                "across all rows? Respond with only the integer."
            )
            answer_spec = AnswerSpec(expected=total, grading_mode=GradingMode.NUMERIC_TOLERANCE, tolerance_abs=0.0)
            skills = ["table_ocr", "multi_row_extraction", "arithmetic"]
        else:  # row_arithmetic
            target_row = rng.choice(rows)
            gross = target_row["Qty"] * target_row["Unit Price ($)"]
            prompt = (
                f"In the 'Hardware Procurement Ledger' table, what is the gross subtotal (Qty × Unit Price) "
                f"for '{target_row['Item']}' before any discount? Respond with only the integer."
            )
            answer_spec = AnswerSpec(expected=gross, grading_mode=GradingMode.NUMERIC_TOLERANCE, tolerance_abs=0.0)
            skills = ["table_ocr", "multi_cell_extraction", "arithmetic"]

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
            scene_spec={"columns": columns, "rows": rows},
            skills_tested=skills,
        )
