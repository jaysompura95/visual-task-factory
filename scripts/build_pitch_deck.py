"""Build a native 16:9 PowerPoint pitch deck (.pptx) for Innodata AI Hackathon Track 2."""

from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

BG_DARK = RGBColor(4, 5, 12)       # #04050c
CARD_BG = RGBColor(17, 24, 39)     # #111827
CARD_BORDER = RGBColor(45, 62, 92)
TEXT_MAIN = RGBColor(238, 240, 246)  # #eef0f6
TEXT_MUTED = RGBColor(185, 190, 207) # #b9becf
ACCENT = RGBColor(56, 189, 248)      # #38bdf8
GOOD = RGBColor(74, 222, 128)
WARN = RGBColor(251, 191, 36)
BAD = RGBColor(248, 113, 113)


def set_bg(slide) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = BG_DARK


def add_kicker(slide, text: str) -> None:
    box = slide.shapes.add_textbox(Inches(0.7), Inches(0.45), Inches(11.9), Inches(0.4))
    tf = box.text_frame
    p = tf.paragraphs[0]
    p.text = text.upper()
    p.font.name = "Calibri"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = ACCENT


def add_title(slide, text: str, size: int = 34, top: float = 0.85) -> None:
    box = slide.shapes.add_textbox(Inches(0.7), Inches(top), Inches(11.9), Inches(0.85))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.name = "Calibri"
    p.font.size = Pt(size)
    p.font.bold = True
    p.font.color.rgb = TEXT_MAIN


def add_card(slide, left: float, top: float, width: float, height: float, title: str, bullets: list[str]) -> None:
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = CARD_BG
    shape.line.color.rgb = CARD_BORDER
    shape.line.width = Pt(1.2)

    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.22)
    tf.margin_right = Inches(0.22)
    tf.margin_top = Inches(0.18)

    p0 = tf.paragraphs[0]
    p0.text = title
    p0.font.name = "Calibri"
    p0.font.size = Pt(18)
    p0.font.bold = True
    p0.font.color.rgb = RGBColor(255, 255, 255)
    p0.space_after = Pt(8)

    for b in bullets:
        p = tf.add_paragraph()
        p.text = f"• {b}" if len(bullets) > 1 else b
        p.font.name = "Calibri"
        p.font.size = Pt(14)
        p.font.color.rgb = TEXT_MUTED
        p.space_after = Pt(6)


def main() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # Slide 1: Title
    s1 = prs.slides.add_slide(blank)
    set_bg(s1)
    add_kicker(s1, "Innodata AI Hackathon · Track 2 (Visual Problem & Model Evaluation)")
    add_title(s1, "Visual Task Factory", size=52, top=1.45)
    sub = s1.shapes.add_textbox(Inches(0.7), Inches(2.45), Inches(11.5), Inches(1.1))
    tf = sub.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "A zero-contamination synthetic visual task generator and two-stage independent verification framework that reveals where multimodal AI succeeds or struggles."
    p.font.name = "Calibri"
    p.font.size = Pt(20)
    p.font.color.rgb = TEXT_MUTED

    add_card(s1, 0.7, 4.3, 3.8, 1.8, "Live Prototype", ["https://visual-task-factory.onrender.com"])
    add_card(s1, 4.75, 4.3, 3.8, 1.8, "GitHub Repository", ["github.com/jaysompura95/visual-task-factory"])
    add_card(s1, 8.8, 4.3, 3.8, 1.8, "Verification Evidence", ["27/27 tests passing (unit, API & mutation)", "45/45 pixel-verified sample tasks"])

    # Slide 2: Prototype Brief
    s2 = prs.slides.add_slide(blank)
    set_bg(s2)
    add_kicker(s2, "Prototype Brief")
    add_title(s2, "Executive Summary & End-to-End Pipeline", size=34)
    add_card(
        s2, 0.7, 1.9, 11.9, 2.2,
        "Prototype Brief",
        [
            "Visual Task Factory (Track 2) is a zero-contamination synthetic benchmark and two-stage independent verification system that tests how accurately multimodal AI models understand images. "
            "It deterministically renders high-contrast PNGs across 5 visual reasoning families (bar charts, line charts, spatial grids, structured tables, visual counting) and 3 structural difficulty tiers, "
            "verifies PNG pixels against ground-truth specs, and diagnoses exact failure modes."
        ],
    )
    add_card(s2, 0.7, 4.35, 3.8, 2.3, "1. Parametric Generation", ["Seed-deterministic Pillow/NumPy rendering across 5 families and 3 structural difficulty tiers."])
    add_card(s2, 4.75, 4.35, 3.8, 2.3, "2. Pixel Integrity Check", ["Independently inspects rendered PNG RGB values against scene_spec so labels never diverge."])
    add_card(s2, 8.8, 4.35, 3.8, 2.3, "3. Failure Diagnostics", ["Extracts answers from prose/JSON/tags and classifies axis swaps, binding errors & off-by-one counts."])

    # Slide 3: Problem Statement
    s3 = prs.slides.add_slide(blank)
    set_bg(s3)
    add_kicker(s3, "Problem Statement")
    add_title(s3, "Multimodal AI Sounds Fluent — Even When Visually Wrong", size=34)
    add_card(s3, 0.7, 1.95, 5.75, 4.6, "Silent VLM Failure Modes", [
        "Misreading non-zero y-axis baselines on bar charts.",
        "Swapping (row, col) coordinates in spatial grids.",
        "Breaking color-shape binding under visual distractors.",
        "Off-by-one errors in dense object counting.",
    ])
    add_card(s3, 6.85, 1.95, 5.75, 4.6, "Gaps in Static Benchmarks", [
        "Public benchmarks suffer from training-set contamination.",
        "Crowd-sourced labels contain human annotation noise.",
        "No automated taxonomy explaining why a model failed.",
    ])

    # Slide 4: USP & Task Variation
    s4 = prs.slides.add_slide(blank)
    set_bg(s4)
    add_kicker(s4, "USP & Task Variation Strategy")
    add_title(s4, "Structural Difficulty Scaling + Mutation-Tested Verifiers", size=34)
    add_card(s4, 0.7, 1.95, 5.75, 4.6, "Structural Variation (Not Rewording)", [
        "Easy: Direct value labels, clean spacing, 0-baseline.",
        "Medium: Hidden value labels (forces axis interpolation), color-shape distractors.",
        "Hard: Non-zero y-axis baselines, multi-crossover lines, dense clutter.",
    ])
    add_card(s4, 6.85, 1.95, 5.75, 4.6, "Mutation-Tested Integrity", [
        "5 automated mutation tests deliberately corrupt expected answers and erase PNG pixels.",
        "verify_task_integrity() catches 100% of broken tasks.",
        "Compares live VLMs (Gemini / OpenAI) against a pure-pixel CV baseline.",
    ])

    # Slide 5: Visual Showcase (5 real PNGs)
    s5 = prs.slides.add_slide(blank)
    set_bg(s5)
    add_kicker(s5, "Visual Task Showcase")
    add_title(s5, "5 Synthetic Visual Reasoning Families", size=34)
    samples = [
        ("Bar Chart (Hard)", "sample_outputs/suite/images/bar_chart_hard_tallest_bar_208_571c77b0.png", "Non-zero baseline & close distractors"),
        ("Line Chart (Hard)", "sample_outputs/suite/images/line_chart_hard_crossover_count_215_2d310994.png", "Multi-series crossover counting"),
        ("Spatial Grid", "sample_outputs/suite/images/spatial_grid_medium_relative_direction_221_b48d2a3c.png", "Relative direction & (row, col)"),
        ("Structured Table", "sample_outputs/suite/images/structured_table_medium_column_sum_230_14666b91.png", "Table OCR & column arithmetic"),
        ("Visual Counting", "sample_outputs/suite/images/visual_counting_medium_filtered_count_240_b071ef5b.png", "Color-shape binding & clutter"),
    ]
    for i, (lbl, img_rel, desc) in enumerate(samples):
        left = 0.55 + i * 2.48
        card = s5.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(1.9), Inches(2.35), Inches(4.65))
        card.fill.solid()
        card.fill.fore_color.rgb = CARD_BG
        card.line.color.rgb = CARD_BORDER
        img_path = Path(img_rel)
        if img_path.exists():
            s5.shapes.add_picture(str(img_path), Inches(left + 0.12), Inches(2.08), width=Inches(2.11))
        tb = s5.shapes.add_textbox(Inches(left + 0.12), Inches(4.5), Inches(2.11), Inches(1.8))
        tf = tb.text_frame
        tf.word_wrap = True
        p0 = tf.paragraphs[0]
        p0.text = lbl
        p0.font.bold = True
        p0.font.size = Pt(14)
        p0.font.color.rgb = RGBColor(255, 255, 255)
        p1 = tf.add_paragraph()
        p1.text = desc
        p1.font.size = Pt(12)
        p1.font.color.rgb = TEXT_MUTED

    # Slide 6: Architecture Flow
    s6 = prs.slides.add_slide(blank)
    set_bg(s6)
    add_kicker(s6, "Architecture & Process Flow")
    add_title(s6, "Two-Stage Verification Pipeline", size=34)
    steps = [
        ("1. Parametric Spec", "Family + Difficulty + Seed"),
        ("2. PNG Renderer", "Pillow + NumPy + scene_spec"),
        ("3. Stage 1 Verifier", "RGB Pixel & Spec Check"),
        ("4. Model Adapters", "Gemini / OpenAI / CV / Sim"),
        ("5. Stage 2 Verifier", "Extract, Grade & Classify"),
    ]
    for i, (st_title, st_desc) in enumerate(steps):
        left = 0.6 + i * 2.46
        add_card(s6, left, 2.2, 2.25, 2.1, st_title, [st_desc])
    add_card(s6, 0.6, 4.75, 12.1, 1.75, "Interfaces & Deployment", [
        "Web Studio & Failure Explorer: Starlette + WebGL2 UI (vtf serve)  |  CLI: vtf generate / verify-suite / eval  |  Docker & Render Blueprint"
    ])

    # Slide 7: Benchmark Findings
    s7 = prs.slides.add_slide(blank)
    set_bg(s7)
    add_kicker(s7, "Validation Evidence & Findings")
    add_title(s7, "45-Task Benchmark Results", size=34)
    tbl_shape = s7.shapes.add_table(4, 6, Inches(0.7), Inches(2.0), Inches(11.9), Inches(2.8))
    tbl = tbl_shape.table
    headers = ["Model", "Type", "Overall Accuracy", "Visual Counting", "Spatial / Table", "Primary Failure Mode"]
    rows = [
        ["sim-vlm-frontier", "Simulated Profile", "88.9% (40/45)", "100.0%", "88.9% / 88.9%", "axis_label_swap"],
        ["sim-vlm-light", "Simulated Profile", "55.6% (25/45)", "33.3%", "55.6% / 66.7%", "axis_label_swap, color_shape_binding"],
        ["pixel-heuristic-cv", "Pure-Pixel CV", "33.3% (15/45)", "88.9%", "0.0% / 0.0%", "refusal (lacks OCR/relations)"],
    ]
    for c_idx, h in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor(30, 41, 59)
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.bold = True
        p.font.size = Pt(13)
        p.font.color.rgb = TEXT_MAIN
    for r_idx, row in enumerate(rows, start=1):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = CARD_BG
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.size = Pt(13)
            p.font.color.rgb = GOOD if (r_idx == 1 and c_idx == 2) else (WARN if (r_idx == 2 and c_idx == 2) else (BAD if (r_idx == 3 and c_idx == 2) else TEXT_MUTED))

    add_card(s7, 0.7, 5.15, 11.9, 1.4, "Automated QA & Repeatability", [
        "All 27 tests (including 5 mutation tests) pass in pytest -v, and all 45 sample tasks pass vtf verify-suite."
    ])

    # Slide 8: Tech Stack & Cost
    s8 = prs.slides.add_slide(blank)
    set_bg(s8)
    add_kicker(s8, "Technology Stack & Cost")
    add_title(s8, "Open-Source, Lightweight & Zero-Cost to Run", size=34)
    add_card(s8, 0.7, 1.95, 5.75, 4.6, "Technology Stack", [
        "Core & Vision: Python 3.12, Pillow, NumPy, Pydantic",
        "Web & API: Starlette, Uvicorn, HTML5/CSS3/JS, WebGL2, Lenis",
        "Model SDKs: google-genai, httpx (OpenAI-compatible)",
        "QA & DevOps: Pytest, Docker, Render, GitHub Actions CI",
    ])
    add_card(s8, 6.85, 1.95, 5.75, 4.6, "Implementation Cost", [
        "$0 Infrastructure: Runs locally, in Docker, or on Render free tier.",
        "$0 Offline Evaluation: Built-in pixel-heuristic-cv and simulated VLM profiles require no API credits.",
        "Optional live Gemini / OpenAI evaluation via user-supplied keys.",
    ])

    # Slide 9: Deliverables
    s9 = prs.slides.add_slide(blank)
    set_bg(s9)
    add_kicker(s9, "Hackathon Deliverables")
    add_title(s9, "Live Demo & Repository Package", size=34)
    add_card(s9, 0.7, 1.95, 5.75, 4.6, "Live Links", [
        "Live Prototype: https://visual-task-factory.onrender.com",
        "GitHub Repo: https://github.com/jaysompura95/visual-task-factory",
    ])
    add_card(s9, 6.85, 1.95, 5.75, 4.6, "Repository Artifacts", [
        "sample_outputs/ (45 verified PNGs + JSON/Markdown reports)",
        "docs/TECHNICAL_DESIGN.md & docs/VALIDATION_EVIDENCE.md",
        "tests/test_mutation_and_validation.py",
        "Dockerfile & render.yaml for one-click cloud deploy",
    ])

    out_path = Path("docs/Visual_Task_Factory_Pitch_Deck.pptx")
    prs.save(out_path)
    print(f"Saved PowerPoint deck to {out_path}")


if __name__ == "__main__":
    main()
