# Validation Evidence & Mutation Testing

## 1. Automated Test Suite (`pytest -v`)
All unit, integration, API, and mutation tests live in `tests/`:
- `tests/test_generators.py`: Parametrized across all **5 families × 3 difficulties × all question types**, verifying PNG creation, determinism, and 100% pass rate on `verify_task_integrity()`.
- `tests/test_verifiers.py`: Tests answer extraction (XML tags, JSON, prose, coordinates), numeric tolerance, off-by-one classification, coordinate swap detection, refusal, and format failure.
- `tests/test_models_and_eval.py`: End-to-end suite generation, JSONL reload, multi-model evaluation, and JSON/Markdown report export.
- `tests/test_web_api.py`: End-to-end Starlette `TestClient` tests for `/`, `/api/meta`, `/api/tasks/generate`, `/api/images/{filename}`, `/api/verify-answer`, and `/api/eval/run`.
- `tests/test_mutation_and_validation.py`: **Mutation tests** proving the verifiers catch deliberately broken ground truth, tampered PNG pixels, and wrong model outputs.

---

## 2. Mutation Testing Matrix (Proving Verifiers Detect Broken Implementations)

| Mutation Case | What Was Deliberately Broken | Expected Verifier Behaviour | Status |
| --- | --- | --- | --- |
| `test_mutation_corrupted_bar_chart_answer_detected` | Corrupted `answer_spec.expected` to a non-tallest category | `verify_task_integrity` returns `passed=False` | Verified |
| `test_mutation_tampered_bar_pixels_detected` | Erased tallest bar pixels in the PNG to background RGB | `verify_task_integrity` detects RGB mismatch (`passed=False`) | Verified |
| `test_mutation_tampered_spatial_grid_object_detected` | Erased a placed shape's pixels in the grid PNG | `verify_task_integrity` detects missing object (`passed=False`) | Verified |
| `test_mutation_broken_counting_ground_truth_detected` | Off-by-one corruption of `expected` count | `verify_task_integrity` catches count mismatch (`passed=False`) | Verified |
| `test_mutation_response_verifier_catches_all_broken_predictions` | Wrong bar, off-by-one count, wrong table sum | `verify_response` marks `is_correct=False` & classifies `ErrorCategory` | Verified |

---

## 3. Sample Suite Evaluation Findings (`sample_outputs/reports/latest_report.md`)
Evaluated on **45 pixel-verified tasks** (3 per family × difficulty, `base_seed=200`):

- **`sim-vlm-frontier`** (Simulated): **88.9%** (40/45) — degrades from 93.3% (`easy`) to 86.7% (`medium`/`hard`); top failure: `axis_label_swap`.
- **`sim-vlm-light`** (Simulated): **55.6%** (25/45) — drops sharply on `visual_counting` (33.3%) and `medium`/`hard` tiers; frequent `axis_label_swap`, `color_shape_binding`, and `numerical_approximation`.
- **`pixel-heuristic-cv`** (Local CV): **33.3%** (15/45) — achieves **88.9%** on `visual_counting` and **44.4%** on `bar_chart` via pure pixel segmentation, while failing/refusing OCR-dependent `spatial_grid` (0%) and `structured_table` (0%).

---

## 4. Reproducing in Docker
```bash
docker build -t visual-task-factory .
docker run --rm visual-task-factory python -m pytest -v
docker run --rm visual-task-factory python -m visual_task_factory verify-suite sample_outputs/suite/tasks.jsonl
```
