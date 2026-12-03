<div align="center">

# Visual Task Factory

**Synthetic Visual Reasoning Task Factory & Two-Stage Independent Verification Framework for Multimodal AI**

[![CI](https://github.com/jaysompura95/visual-task-factory/actions/workflows/ci.yml/badge.svg)](https://github.com/jaysompura95/visual-task-factory/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-22c55e.svg)](LICENSE)
[![Docker Ready](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)](Dockerfile)
[![Hackathon Track 2](https://img.shields.io/badge/Innodata%20AI%20Hackathon-Track%202-818cf8)](#hackathon-deliverables-innodata-ai-hackathon--track-2)

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/jaysompura95/visual-task-factory)

</div>

---

## Why Visual Task Factory?

Multimodal AI models can sound fluent while silently misreading non-zero chart baselines, swapping `(row, col)` coordinates, failing color-shape binding, or miscounting dense objects. Static public benchmarks suffer from training-set contamination and unverified labels.

**Visual Task Factory** solves this with a closed-loop, zero-contamination synthetic pipeline:

1. **Parametric Visual Generators (5 Families × 3 Difficulties)** — Render high-contrast PNG stimuli directly from structured ground-truth world states (`SHA-256` seed-deterministic).
2. **Stage 1: Pre-Flight Pixel & Spec Integrity Verifier** — Independently recomputes ground truth from `scene_spec` *and* inspects rendered PNG pixels (bar column RGB heights, line marker ink, grid cell and object bounding boxes) so images and labels cannot diverge.
3. **Stage 2: Multi-Mode Response Verifier & Failure Taxonomy** — Extracts answers from free-form prose, `<answer>` tags, JSON, or coordinate tuples, grades with exact/tolerance/coordinate rules, and diagnoses *why* a model failed (`off_by_one_count`, `spatial_confusion`, `color_shape_binding`, `axis_label_swap`, `numerical_approximation`, `format_failure`, `refusal`).

---

## System Architecture

```mermaid
flowchart LR
    A["Parametric Generator\n(Seed + Difficulty)"] --> B["Rendered PNG + scene_spec"]
    B --> C["Stage 1: Pixel Integrity Verifier\n(RGB & Ground-Truth Recomputation)"]
    C -->|Verified Task| D["Model Adapters\n(Gemini / OpenAI / Pixel-CV / Sim-VLM)"]
    D --> E["Stage 2: Response Verifier\n(Extraction + Tolerance + Taxonomy)"]
    E --> F["Leaderboard, Heatmap &\nFailure Explorer Dashboard"]
```

---

## Visual Task Showcase (Generated Samples)

| Bar Chart (Hard · Non-Zero Baseline) | Line Chart (Hard · Multi-Crossover) | Spatial Grid (Medium · Relative Dir) |
| :---: | :---: | :---: |
| ![Bar Chart](sample_outputs/suite/images/bar_chart_hard_tallest_bar_208_571c77b0.png) | ![Line Chart](sample_outputs/suite/images/line_chart_hard_crossover_count_215_2d310994.png) | ![Spatial Grid](sample_outputs/suite/images/spatial_grid_medium_relative_direction_221_b48d2a3c.png) |

| Structured Table (Medium · Column Sum) | Visual Counting (Medium · Color-Shape Binding) |
| :---: | :---: |
| ![Structured Table](sample_outputs/suite/images/structured_table_medium_column_sum_230_14666b91.png) | ![Visual Counting](sample_outputs/suite/images/visual_counting_medium_filtered_count_240_b071ef5b.png) |

---

## Task Families & Structural Variation

| Family | Question Types | What It Stress-Tests |
| --- | --- | --- |
| `bar_chart` | `tallest_bar`, `shortest_bar`, `value_lookup`, `difference`, `count_above_threshold` | Axis interpolation, non-zero baselines (`hard`), close distractors |
| `line_chart` | `peak_point`, `series_comparison`, `trend_direction`, `crossover_count` | Multi-series legend grounding, line tracking, intersection counting |
| `spatial_grid` | `locate_object`, `relative_direction`, `count_color_shape`, `manhattan_distance` | `(row, col)` grounding, relational reasoning, color-shape binding |
| `structured_table` | `cell_lookup`, `max_column_item`, `column_sum`, `row_arithmetic` | Table OCR, row/column alignment, multi-cell arithmetic |
| `visual_counting` | `exact_count`, `filtered_count`, `majority_color`, `largest_object_color` | Subitizing, dense object counting, distractor suppression, scale invariance |

---

## Sample Benchmark Results (45 Verified Tasks)

From [`sample_outputs/reports/latest_report.md`](sample_outputs/reports/latest_report.md):

| Model | Mode | Accuracy | Mean Score | Avg Latency |
| --- | --- | ---: | ---: | ---: |
| `sim-vlm-frontier` | Simulated Profile | **88.9%** (40/45) | 0.906 | 461.5 ms |
| `sim-vlm-light` | Simulated Profile | **55.6%** (25/45) | 0.604 | 255.7 ms |
| `pixel-heuristic-cv` | Local CV Baseline | **33.3%** (15/45) | 0.344 | 8.8 ms |

> `pixel-heuristic-cv` achieves **88.9%** on `visual_counting` via pure-pixel blob segmentation while refusing OCR-dependent `spatial_grid` and `structured_table` tasks (`0.0%`), highlighting the boundary between classical CV and multimodal reasoning.

---

## Quickstart

### 1. Launch Web Dashboard
```powershell
# PowerShell (no editable install required)
$env:PYTHONPATH = "src"
python -m visual_task_factory serve
# Open http://127.0.0.1:8000
```
Or install in editable mode:
```bash
pip install -e ".[dev]"
vtf serve
```

### 2. CLI Pipeline
```bash
# Generate a 30-task pixel-verified suite
vtf generate --out outputs/suite --per-combo 2 --seed 100

# Independently verify PNG pixels & ground-truth consistency
vtf verify-suite outputs/suite/tasks.jsonl

# Evaluate offline baselines
vtf eval --suite-dir outputs/suite --models sim-vlm-frontier,sim-vlm-light,pixel-heuristic-cv

# Evaluate live Gemini or OpenAI-compatible vision models
export GEMINI_API_KEY="your-key"
vtf eval --suite-dir outputs/suite --models gemini:gemini-2.5-flash,sim-vlm-frontier
```

### 3. Docker
```bash
docker build -t visual-task-factory .
docker run --rm -p 8000:8000 visual-task-factory
```

---

## Running Tests (Unit, API & Mutation Suite)

```bash
pytest -v
```
Includes **27 tests** across all 5 generators, response verifiers, web API endpoints, and **mutation tests** (`tests/test_mutation_and_validation.py`) proving the verifiers catch corrupted ground truth and tampered PNG pixels.

---

## Hackathon Deliverables (Innodata AI Hackathon — Track 2)

- **Technical Design**: [`docs/TECHNICAL_DESIGN.md`](docs/TECHNICAL_DESIGN.md)
- **Validation Evidence & Mutation Tests**: [`docs/VALIDATION_EVIDENCE.md`](docs/VALIDATION_EVIDENCE.md) & [`tests/test_mutation_and_validation.py`](tests/test_mutation_and_validation.py)
- **Sample Outputs (45 Verified Tasks + Reports)**: [`sample_outputs/suite/tasks.jsonl`](sample_outputs/suite/tasks.jsonl) & [`sample_outputs/reports/latest_report.md`](sample_outputs/reports/latest_report.md)
- **Demo Walkthrough Script**: [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md)
- **One-Click Cloud Deploy**: [`render.yaml`](render.yaml) + [`Dockerfile`](Dockerfile)
