"""Build the 11-slide Innodata AI Hackathon PowerPoint deck (.pptx) for Track 2."""

from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

BG_DARK = RGBColor(4, 5, 12)         # #04050c
CARD_BG = RGBColor(17, 24, 39)       # #111827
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
    p = box.text_frame.paragraphs[0]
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
    p0.font.size = Pt(17)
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

    # Slide 1: Cover (Template Slide 1)
    s1 = prs.slides.add_slide(blank)
    set_bg(s1)
    add_kicker(s1, "Innodata AI Hackathon · Track 2 (Visual Problem & Model Evaluation)")
    add_title(s1, "Visual Task Factory", size=50, top=1.25)
    sub = s1.shapes.add_textbox(Inches(0.7), Inches(2.2), Inches(11.8), Inches(0.8))
    sub.text_frame.word_wrap = True
    p = sub.text_frame.paragraphs[0]
    p.text = "Build the engines that benchmark the future of AI."
    p.font.size = Pt(20)
    p.font.color.rgb = TEXT_MUTED

    add_card(s1, 0.7, 3.3, 11.9, 2.2, "Team & Problem Statement", [
        "Team Name: Visual Task Factory",
        "Team Leader Name: Jay Sompura",
        "Problem Statement: Generate synthetic visual tasks and use independently verified answers to evaluate how accurately multimodal AI understands images.",
    ])
    add_card(s1, 0.7, 5.75, 5.8, 1.1, "Live Prototype", ["https://visual-task-factory.onrender.com"])
    add_card(s1, 6.8, 5.75, 5.8, 1.1, "GitHub Repository", ["https://github.com/jaysompura95/visual-task-factory"])

    # Slide 2: Brief about the Idea & Prototype Brief (Template Slide 2)
    s2 = prs.slides.add_slide(blank)
    set_bg(s2)
    add_kicker(s2, "Slide 2 · Brief about the Idea")
    add_title(s2, "Prototype Brief & Core Concept", size=34)
    add_card(s2, 0.7, 1.9, 11.9, 2.35, "Prototype Brief", [
        "Visual Task Factory (Track 2) is a zero-contamination synthetic benchmark and two-stage independent verification system that tests how accurately multimodal AI models understand images. "
        "It deterministically renders high-contrast PNGs across 5 visual reasoning families (bar charts, line charts, spatial grids, structured tables, visual counting) and 3 structural difficulty tiers, "
        "verifies PNG pixels against ground-truth specs, and diagnoses exact failure modes."
    ])
    add_card(s2, 0.7, 4.5, 3.8, 2.2, "1. Parametric Generation", ["Seed-deterministic Pillow/NumPy rendering across 5 families and 3 structural difficulty tiers."])
    add_card(s2, 4.75, 4.5, 3.8, 2.2, "2. Pixel Integrity Check", ["Independently inspects rendered PNG RGB values against scene_spec so labels never diverge."])
    add_card(s2, 8.8, 4.5, 3.8, 2.2, "3. Failure Diagnostics", ["Extracts answers from prose/JSON/tags and classifies axis swaps, binding errors & off-by-one counts."])

    # Slide 3: Opportunity & USP (Template Slide 3)
    s3 = prs.slides.add_slide(blank)
    set_bg(s3)
    add_kicker(s3, "Slide 3 · Opportunity & USP")
    add_title(s3, "How It Differs & Solves the Problem", size=34)
    add_card(s3, 0.7, 1.95, 5.75, 4.65, "Why Existing Benchmarks Fall Short", [
        "Static public benchmarks suffer from training-set contamination.",
        "Crowd-sourced labels often contain human annotation errors.",
        "VLMs sound fluent even while misreading non-zero chart baselines, swapping (row, col) coordinates, or miscounting dense objects.",
    ])
    add_card(s3, 6.85, 1.95, 5.75, 4.65, "USP of Visual Task Factory", [
        "Structural difficulty scaling (non-zero baselines, hidden labels, multi-crossover lines, binding distractors) instead of cosmetic rewording.",
        "Two-stage independent verification + 5 mutation tests proving verifiers catch tampered PNGs and corrupted ground truth.",
        "Actionable error taxonomy diagnosing exact failure reasons.",
    ])

    # Slide 4: List of Features + Visual Showcase (Template Slide 4)
    s4 = prs.slides.add_slide(blank)
    set_bg(s4)
    add_kicker(s4, "Slide 4 · List of Features")
    add_title(s4, "5 Synthetic Visual Reasoning Families & Features", size=34)
    samples = [
        ("Bar Chart (Hard)", "sample_outputs/suite/images/bar_chart_hard_tallest_bar_208_571c77b0.png", "Non-zero baselines & close distractors"),
        ("Line Chart (Hard)", "sample_outputs/suite/images/line_chart_hard_crossover_count_215_2d310994.png", "Multi-series crossover counting"),
        ("Spatial Grid", "sample_outputs/suite/images/spatial_grid_medium_relative_direction_221_b48d2a3c.png", "Relative direction & (row, col)"),
        ("Structured Table", "sample_outputs/suite/images/structured_table_medium_column_sum_230_14666b91.png", "Table OCR & column arithmetic"),
        ("Visual Counting", "sample_outputs/suite/images/visual_counting_medium_filtered_count_240_b071ef5b.png", "Color-shape binding & clutter"),
    ]
    for i, (lbl, img_rel, desc) in enumerate(samples):
        left = 0.55 + i * 2.48
        card = s4.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(1.85), Inches(2.35), Inches(3.8))
        card.fill.solid()
        card.fill.fore_color.rgb = CARD_BG
        card.line.color.rgb = CARD_BORDER
        img_path = Path(img_rel)
        if img_path.exists():
            s4.shapes.add_picture(str(img_path), Inches(left + 0.12), Inches(2.0), width=Inches(2.11))
        tb = s4.shapes.add_textbox(Inches(left + 0.12), Inches(4.35), Inches(2.11), Inches(1.15))
        tf = tb.text_frame
        tf.word_wrap = True
        p0 = tf.paragraphs[0]
        p0.text = lbl
        p0.font.bold = True
        p0.font.size = Pt(13)
        p0.font.color.rgb = RGBColor(255, 255, 255)
        p1 = tf.add_paragraph()
        p1.text = desc
        p1.font.size = Pt(11)
        p1.font.color.rgb = TEXT_MUTED
    add_card(s4, 0.55, 5.85, 12.25, 1.15, "Integrated Test Runner & Reporting", [
        "Executes evaluation suites across Gemini, OpenAI, Pixel-CV & Simulated VLMs; exports JSON/Markdown reports and interactive heatmaps."
    ])

    # Slide 5: Process Flow Diagram (Template Slide 5)
    s5 = prs.slides.add_slide(blank)
    set_bg(s5)
    add_kicker(s5, "Slide 5 · Process Flow Diagram")
    add_title(s5, "End-to-End Task Generation & Verification Flow", size=34)
    steps = [
        ("1. Parametric Spec", "Family + Difficulty + Seed"),
        ("2. PNG Renderer", "Pillow + NumPy + scene_spec"),
        ("3. Stage 1 Verifier", "RGB Pixel & Spec Check"),
        ("4. Model Adapters", "Gemini / OpenAI / CV / Sim"),
        ("5. Stage 2 Verifier", "Extract, Grade & Classify"),
    ]
    for i, (st_title, st_desc) in enumerate(steps):
        left = 0.6 + i * 2.46
        add_card(s5, left, 2.25, 2.25, 2.2, st_title, [st_desc])
    add_card(s5, 0.6, 4.85, 12.1, 1.7, "Diagnostic Output", [
        "Produces Leaderboard, Model × Task Family Accuracy Matrix, Error Taxonomy Breakdown, and Filterable Failure Cards."
    ])

    # Slide 6: Wireframes / Mock Diagrams & Live UI (Template Slide 6)
    s6 = prs.slides.add_slide(blank)
    set_bg(s6)
    add_kicker(s6, "Slide 6 · Wireframes & Live Prototype")
    add_title(s6, "WebGL Studio & CLI Interfaces", size=34)
    add_card(s6, 0.7, 1.95, 5.75, 4.65, "Web Dashboard (visual-task-factory.onrender.com)", [
        "Tab 1 — Task Factory Studio: Stress-test preset chips, family/difficulty/seed controls, pixel-verified PNG preview, JSON inspector & Live Answer Verifier Probe.",
        "Tab 2 — Benchmark & Failure Explorer: KPI cards, Leaderboard, Model × Family heatmap, Failure Taxonomy chart & zoomable failure cards.",
    ])
    add_card(s6, 6.85, 1.95, 5.75, 4.65, "CLI & Docker Automation", [
        "vtf generate: Generate reproducible suites + tasks.jsonl",
        "vtf verify-suite: Run pixel-level integrity checks",
        "vtf eval: Benchmark models and save JSON/MD reports",
        "vtf serve: Launch Starlette + WebGL2 dashboard",
    ])

    # Slide 7: Architecture Diagram (Template Slide 7)
    s7 = prs.slides.add_slide(blank)
    set_bg(s7)
    add_kicker(s7, "Slide 7 · Architecture Diagram")
    add_title(s7, "Modular 4-Layer System Architecture", size=34)
    add_card(s7, 0.7, 1.95, 5.75, 2.15, "1. Generation Layer (generators/)", [
        "BarChart, LineChart, SpatialGrid, StructuredTable, VisualCounting + deterministic SHA-256 RNG."
    ])
    add_card(s7, 6.85, 1.95, 5.75, 2.15, "2. Verification Layer (verifiers/)", [
        "integrity.py (RGB pixel & spec recomputation) + response.py (extractor, tolerance grader, ErrorCategory)."
    ])
    add_card(s7, 0.7, 4.4, 5.75, 2.15, "3. Model Adapter Layer (models/)", [
        "GeminiVisionModel, OpenAICompatibleVisionModel, PixelHeuristicCVModel, SimulatedVLMModel."
    ])
    add_card(s7, 6.85, 4.4, 5.75, 2.15, "4. Evaluation & Serving Layer (eval/, web/)", [
        "Benchmark suite builder, runner, Markdown/JSON reporter, Starlette + Uvicorn API & WebGL2 UI."
    ])

    # Slide 8: Technologies Used (Template Slide 8)
    s8 = prs.slides.add_slide(blank)
    set_bg(s8)
    add_kicker(s8, "Slide 8 · Technologies Used")
    add_title(s8, "Technology Stack & Benchmark Findings", size=34)
    add_card(s8, 0.7, 1.9, 11.9, 1.75, "Technology Stack", [
        "Python 3.12 · Pillow (PIL) · NumPy · Pydantic · Starlette · Uvicorn · Click · Google GenAI SDK · HTTPX · Pytest (unit, API & mutation) · HTML5/CSS3/JS · WebGL2 · Lenis · Docker · Render · GitHub Actions CI"
    ])
    tbl_shape = s8.shapes.add_table(4, 6, Inches(0.7), Inches(3.95), Inches(11.9), Inches(2.65))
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
        p.font.size = Pt(12)
        p.font.color.rgb = TEXT_MAIN
    for r_idx, row in enumerate(rows, start=1):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = CARD_BG
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.size = Pt(12)
            p.font.color.rgb = GOOD if (r_idx == 1 and c_idx == 2) else (WARN if (r_idx == 2 and c_idx == 2) else (BAD if (r_idx == 3 and c_idx == 2) else TEXT_MUTED))

    # Slide 9: Estimated Implementation Cost (Template Slide 9)
    s9 = prs.slides.add_slide(blank)
    set_bg(s9)
    add_kicker(s9, "Slide 9 · Estimated Implementation Cost")
    add_title(s9, "Lightweight, Open-Source & Zero-Cost to Run", size=34)
    add_card(s9, 0.7, 1.95, 3.8, 4.4, "$0 Infrastructure", [
        "Runs locally, in Docker, or on Render's free tier using open-source Python libraries."
    ])
    add_card(s9, 4.75, 1.95, 3.8, 4.4, "$0 Offline Evaluation", [
        "Built-in pixel-heuristic-cv and simulated VLM profiles run with zero API spend."
    ])
    add_card(s9, 8.8, 1.95, 3.8, 4.4, "Optional Live VLM Credits", [
        "Pay-as-you-go or event API credits when evaluating gemini-2.5-flash or gpt-4o."
    ])

    # Slide 10: Hackathon Deliverables (Template Slide 10)
    s10 = prs.slides.add_slide(blank)
    set_bg(s10)
    add_kicker(s10, "Slide 10 · Hackathon Deliverables")
    add_title(s10, "Complete Submission Package", size=34)
    add_card(s10, 0.7, 1.95, 5.75, 4.6, "Live Links & Code", [
        "Live Prototype: https://visual-task-factory.onrender.com",
        "GitHub Repo: https://github.com/jaysompura95/visual-task-factory",
        "Docker & Render: Dockerfile + render.yaml + GitHub Actions CI",
    ])
    add_card(s10, 6.85, 1.95, 5.75, 4.6, "Sample Outputs, Validation & Docs", [
        "sample_outputs/: 45 verified PNG tasks + JSON/Markdown reports",
        "27/27 passing tests in pytest -v (including 5 mutation tests)",
        "docs/: TECHNICAL_DESIGN.md, VALIDATION_EVIDENCE.md, DEMO_SCRIPT.md",
    ])

    # Slide 11: Thank You (Template Slide 11)
    s11 = prs.slides.add_slide(blank)
    set_bg(s11)
    add_kicker(s11, "Innodata AI Hackathon · Track 2")
    add_title(s11, "Thank You!", size=54, top=2.1)
    add_card(s11, 0.7, 3.6, 11.9, 2.2, "Visual Task Factory — Jay Sompura", [
        "Live Prototype: https://visual-task-factory.onrender.com",
        "GitHub Repository: https://github.com/jaysompura95/visual-task-factory",
    ])

    out_path = Path("docs/Visual_Task_Factory_Pitch_Deck.pptx")
    prs.save(out_path)
    print(f"Saved 11-slide PowerPoint deck to {out_path}")


if __name__ == "__main__":
    main()
