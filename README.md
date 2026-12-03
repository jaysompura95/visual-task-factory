# Visual Task Factory

> **Generate deterministic synthetic visual reasoning tasks, independently verify image-to-answer integrity at the pixel level, and benchmark where multimodal AI models succeed or fail.**

## Why Visual Task Factory?

Multimodal AI models can sound fluent while silently misreading non-zero chart baselines, swapping `(row, col)` coordinates, failing color-shape binding, or miscounting dense objects. Static public benchmarks suffer from training-set contamination and unverified labels.

**Visual Task Factory** solves this with a closed-loop synthetic pipeline:
1. **Parametric Visual Task Generators (5 Families × 3 Difficulties)** — Render high-contrast PNG stimuli directly from structured ground-truth world states (`seed`-deterministic, zero contamination).
2. **Two-Stage Independent Verification**:
   - **Pre-flight Pixel & Spec Integrity Verifier**: Independently recomputes ground truth from `scene_spec` *and* inspects rendered PNG pixels (bar column RGB heights, grid cell foregrounds, object bounding boxes) so images and labels cannot diverge.
   - **Multi-Mode Response Verifier & Failure Taxonomy**: Extracts answers from free-form text, `<answer>` tags, JSON, or coordinate formats, grades with exact/tolerance/coordinate rules, and classifies errors (`off_by_one_count`, `spatial_confusion`, `color_shape_binding`, `axis_label_swap`, `numerical_approximation`, `format_failure`, `refusal`).
3. **Model Evaluation & Failure Explorer** — Compare live multimodal LLMs (`gemini:...`, `openai:...`), a pure-pixel classical CV baseline (`pixel-heuristic-cv`), and calibrated offline VLM profiles (`sim-vlm-frontier`, `sim-vlm-light`).

---

## Task Families

| Family | Question Types | What It Stress-Tests |
| --- | --- | --- |
| `bar_chart` | `tallest_bar`, `shortest_bar`, `value_lookup`, `difference`, `count_above_threshold` | Axis interpolation, non-zero baselines (`hard`), close distractors |
| `line_chart` | `peak_point`, `series_comparison`, `trend_direction`, `crossover_count` | Multi-series legend grounding, line tracking, intersection counting |
| `spatial_grid` | `locate_object`, `relative_direction`, `count_color_shape`, `manhattan_distance` | `(row, col)` grounding, relational reasoning, color-shape binding |
| `structured_table` | `cell_lookup`, `max_column_item`, `column_sum`, `row_arithmetic` | Table OCR, row/column alignment, multi-cell arithmetic |
| `visual_counting` | `exact_count`, `filtered_count`, `majority_color`, `largest_object_color` | Subitizing, dense object counting, distractor suppression, scale invariance |

---

## Quickstart

### 1. Install (or run directly from `src/`)
```bash
pip install -e ".[dev]"
```
Or run directly without installing:
```powershell
# PowerShell
$env:PYTHONPATH = "src"
python -m visual_task_factory serve
```

### 2. Launch the Web Studio & Benchmark Dashboard
```bash
vtf serve
# Open http://127.0.0.1:8000
```
- **Tab 1 — Task Factory Studio**: Generate any task family/difficulty/seed, inspect the PNG, view pixel-level integrity verification details, and test answers directly against the verifier.
- **Tab 2 — Benchmark & Failure Explorer**: Run multi-model evaluations, inspect the Model × Family accuracy heatmap, and filter failure cards side-by-side with the rendered images.

### 3. Run via CLI
```bash
# Generate a 30-task verified benchmark suite
vtf generate --out outputs/suite --per-combo 2 --seed 100

# Verify pixel & ground-truth integrity of an existing suite
vtf verify-suite outputs/suite/tasks.jsonl

# Evaluate built-in baselines offline
vtf eval --suite-dir outputs/suite --models sim-vlm-frontier,sim-vlm-light,pixel-heuristic-cv

# Evaluate live Gemini or OpenAI-compatible vision models
export GEMINI_API_KEY="your-key"
vtf eval --suite-dir outputs/suite --models gemini:gemini-2.5-flash,sim-vlm-frontier
```

---

## Architecture

```text
src/visual_task_factory/
├── schemas.py              # Pydantic task, integrity, response, and report models
├── generators/             # 5 deterministic Pillow/NumPy visual generators
│   ├── bar_chart.py
│   ├── line_chart.py
│   ├── spatial_grid.py
│   ├── structured_table.py
│   └── visual_counting.py
├── verifiers/
│   ├── integrity.py        # Pixel-level & scene_spec independent pre-flight check
│   └── response.py         # Answer extraction, tolerance grading, error taxonomy
├── models/
│   ├── pixel_heuristic.py  # Pure-pixel NumPy/PIL classical CV baseline
│   ├── simulated.py        # Calibrated offline VLM profiles (explicitly marked)
│   ├── gemini.py           # Live Google GenAI multimodal adapter
│   └── openai_compat.py    # Live OpenAI / OpenRouter / Ollama / vLLM adapter
├── eval/                   # Suite builder, evaluation runner, JSON/MD report exporter
└── web/                    # Starlette REST API + zero-CDN interactive dashboard
```

---

## Running Tests

```bash
pytest -v
```

---

## Hackathon Deliverables (Innodata AI Hackathon — Track 2)

- **Technical Design**: [`docs/TECHNICAL_DESIGN.md`](docs/TECHNICAL_DESIGN.md)
- **Validation Evidence & Mutation Tests**: [`docs/VALIDATION_EVIDENCE.md`](docs/VALIDATION_EVIDENCE.md) & [`tests/test_mutation_and_validation.py`](tests/test_mutation_and_validation.py)
- **Sample Outputs (45 Verified Tasks + Reports)**: [`sample_outputs/suite/tasks.jsonl`](sample_outputs/suite/tasks.jsonl) & [`sample_outputs/reports/latest_report.md`](sample_outputs/reports/latest_report.md)
- **Demo Walkthrough Script**: [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md)
- **Docker**: `docker build -t visual-task-factory . && docker run --rm visual-task-factory python -m pytest -v`
