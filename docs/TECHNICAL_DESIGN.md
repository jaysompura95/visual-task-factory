# Technical Design — Visual Task Factory (Track 2)

## 1. Problem & Practical Impact
Multimodal AI models frequently produce fluent, confident answers while failing on exact visual grounding: misreading non-zero y-axis baselines on charts, swapping `(row, col)` grid coordinates, confusing color-shape bindings, or miscounting dense objects. Static benchmarks suffer from data contamination and noisy crowd-sourced labels.

**Visual Task Factory** provides a zero-contamination, deterministic synthetic benchmark generator paired with a **two-stage independent verification engine** and a **failure-mode diagnostic suite** so teams can pinpoint *which* visual reasoning skills fail before deploying multimodal models in analytics, document OCR, or robotics/UI grounding.

---

## 2. Task Variation Strategy (Structural, Not Cosmetic)
Per the hackathon specification, tasks vary in **behaviour, visual rules, and cognitive difficulty** rather than simple rewording:

| Family | Easy | Medium | Hard |
| --- | --- | --- | --- |
| `bar_chart` | 4–5 bars, direct value labels, 0 baseline | 6–7 bars, **no value labels** (forces axis interpolation) | 7–9 bars, **non-zero y-axis baseline**, close runner-up distractors |
| `line_chart` | 1–2 series, 5 points | 2 series, 6 points, legend grounding | 2–3 series, 8 points, multi-crossover tracking |
| `spatial_grid` | 3×3 grid, 4–5 items | 4×4 grid, 7–10 items, binding distractors | 5×5 grid, 12–17 items, multi-hop Manhattan distance |
| `structured_table` | 4 rows, no discount column | 6 rows, discount column, multi-cell math | 8 rows, smaller monospace typography, dense scanning |
| `visual_counting` | 5–8 well-separated objects | 10–15 objects, color-shape binding distractors | 17–25 closely packed objects, extreme scale variance |

Every task is deterministically seeded (`SHA-256` derived per `(family, difficulty, question_type, seed)`), guaranteeing 100% repeatability across machines and Docker containers.

---

## 3. Two-Stage Independent Verification
1. **Stage 1 — Pre-Flight Pixel & Spec Integrity (`verifiers/integrity.py`)**:
   - Independently recomputes expected answers from raw `scene_spec` and checks uniqueness invariants (e.g., no tied `tallest_bar` or `majority_color`).
   - Reads the rendered PNG as a NumPy RGB array and verifies pixel-level agreement (bar column RGB heights match `value` ordering; spatial grid cells and scattered objects contain expected foreground RGB inside their bounding boxes).
2. **Stage 2 — Multi-Mode Response Verifier (`verifiers/response.py`)**:
   - Extracts candidate answers from plain text, `<answer>...</answer>`, JSON `{"answer": ...}`, `Answer:` prefixes, or coordinate tuples `(r, c)` / `Row r, Col c`.
   - Grades via `exact_normalized`, `numeric_tolerance`, or `coordinate_pair` and assigns a diagnostic `ErrorCategory` (`off_by_one_count`, `spatial_confusion`, `color_shape_binding`, `axis_label_swap`, `numerical_approximation`, `format_failure`, `refusal`).

---

## 4. Model Choices & Reused Components
- **Reused Libraries**: `Pillow` (PNG rendering), `NumPy` (pixel-level integrity & CV baseline), `Pydantic` (strict schemas), `Starlette` + `Uvicorn` (REST API & web UI), `Click` (CLI), `google-genai` (Gemini adapter), `httpx` (OpenAI-compatible adapter), `pytest` (automated & mutation testing).
- **Evaluated Baselines**:
  - `pixel-heuristic-cv`: Pure-pixel NumPy/PIL connected-component & column-height baseline (no OCR, no ground-truth access). Demonstrates that classical CV solves clean blob counting (`88.9%` on `visual_counting`) while failing on relational/OCR tasks (`0%` on `spatial_grid` and `structured_table`).
  - `sim-vlm-frontier` / `sim-vlm-light`: Calibrated offline VLM profiles (`is_simulated=True`) for deterministic, zero-key benchmarking in Docker/CI.
  - Live adapters (`gemini:<model_id>`, `openai:<model_id>`): Plug in any frontier VLM via `GEMINI_API_KEY` or `OPENAI_API_KEY`.

---

## 5. Core Assumptions & Limitations
- Synthetic 2D stimuli isolate visual-reasoning primitives cleanly, though they do not replace real-world photographic noise.
- Simulated VLM profiles are explicitly tagged `is_simulated=True` in every JSON/Markdown report and UI badge so they are never confused with live API evaluations.
