# Walkthrough Demo Script (3–4 Minutes)

1. **Intro (0:00–0:30)**: Explain the problem — multimodal models sound fluent even when misreading non-zero chart baselines, swapping `(row, col)` coordinates, or miscounting dense objects.
2. **Task Factory Studio (0:30–1:30)**:
   - Run `python -m visual_task_factory serve` and open `http://127.0.0.1:8000`.
   - Generate a `hard` `bar_chart` (point out the non-zero baseline and green **Pixel & Spec Integrity Verified** badge).
   - Generate a `spatial_grid` task and test both a valid answer (`(r, c)`) and a swapped coordinate (`(c, r)`) in the **Live Answer Verifier Probe** to show `spatial_confusion` detection.
3. **Benchmark & Failure Explorer (1:30–2:45)**:
   - Switch to **Benchmark & Failure Explorer** and click **Run Multi-Model Evaluation**.
   - Show the **Leaderboard**, **Model × Task Family Accuracy Matrix**, and filter **Failures Only** to inspect side-by-side PNGs + failure categories.
4. **CLI, Mutation Tests & Docker Repeatability (2:45–3:30)**:
   - Run `python -m pytest -v` (27 tests including mutation tests) and `python -m visual_task_factory verify-suite sample_outputs/suite/tasks.jsonl`.
