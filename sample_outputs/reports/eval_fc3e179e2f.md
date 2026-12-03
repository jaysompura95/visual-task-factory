# Visual Task Factory — Evaluation Report (`eval_fc3e179e2f`)

- **Generated:** 2026-12-03T10:09:14.608280+00:00
- **Total Tasks:** 45
- **Models Evaluated:** 3

## Leaderboard

| Model | Mode | Accuracy | Mean Score | Avg Latency (ms) |
| --- | --- | ---: | ---: | ---: |
| `sim-vlm-frontier` | Simulated Profile | 88.9% (40/45) | 0.906 | 461.5 |
| `sim-vlm-light` | Simulated Profile | 55.6% (25/45) | 0.604 | 255.7 |
| `pixel-heuristic-cv` | Live / Heuristic | 33.3% (15/45) | 0.344 | 8.8 |

## Accuracy by Task Family

| Model | bar_chart | line_chart | spatial_grid | structured_table | visual_counting |
| --- | ---: | ---: | ---: | ---: | ---: |
| `sim-vlm-frontier` | 77.8% | 88.9% | 88.9% | 88.9% | 100.0% |
| `sim-vlm-light` | 66.7% | 55.6% | 55.6% | 66.7% | 33.3% |
| `pixel-heuristic-cv` | 44.4% | 33.3% | 0.0% | 0.0% | 88.9% |

## Accuracy by Difficulty

| Model | Easy | Medium | Hard |
| --- | ---: | ---: | ---: |
| `sim-vlm-frontier` | 93.3% | 86.7% | 86.7% |
| `sim-vlm-light` | 73.3% | 40.0% | 53.3% |
| `pixel-heuristic-cv` | 33.3% | 26.7% | 40.0% |

## Failure Mode Diagnostics

- **`sim-vlm-frontier`**: `axis_label_swap`: 2, `hallucination`: 1, `numerical_approximation`: 1, `spatial_confusion`: 1
- **`sim-vlm-light`**: `axis_label_swap`: 7, `color_shape_binding`: 5, `numerical_approximation`: 5, `spatial_confusion`: 3
- **`pixel-heuristic-cv`**: `refusal`: 23, `axis_label_swap`: 3, `hallucination`: 3, `numerical_approximation`: 1

## Key Diagnostic Insights

- Top performer: sim-vlm-frontier achieved 88.9% accuracy (40/45 tasks, avg latency 462 ms).
- sim-vlm-frontier performed best on 'visual_counting' (100.0%) and struggled most on 'bar_chart' (77.8%).
- sim-vlm-frontier primary failure mode: axis_label_swap (2 occurrences).
- sim-vlm-light performed best on 'bar_chart' (66.7%) and struggled most on 'visual_counting' (33.3%).
- sim-vlm-light primary failure mode: axis_label_swap (7 occurrences).
- pixel-heuristic-cv performed best on 'visual_counting' (88.9%) and struggled most on 'spatial_grid' (0.0%).
- pixel-heuristic-cv primary failure mode: refusal (23 occurrences).
