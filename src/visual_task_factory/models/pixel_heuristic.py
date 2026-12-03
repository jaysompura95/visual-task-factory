from __future__ import annotations

import time
from collections import deque
import numpy as np
from PIL import Image

from visual_task_factory.generators.base import PALETTE
from visual_task_factory.models.base import BaseVisionModel
from visual_task_factory.schemas import ModelResponse, TaskFamily, VisualTask


def _nearest_palette_name(rgb: np.ndarray) -> str:
    best_name = "blue"
    best_dist = float("inf")
    for name, ref in PALETTE:
        d = float(np.linalg.norm(rgb - np.array(ref, dtype=np.float32)))
        if d < best_dist:
            best_dist = d
            best_name = name
    return best_name


def _find_blobs(mask: np.ndarray, rgb_arr: np.ndarray, min_pixels: int = 25) -> list[dict]:
    h, w = mask.shape
    visited = np.zeros((h, w), dtype=bool)
    blobs: list[dict] = []

    ys, xs = np.where(mask)
    for sy, sx in zip(ys.tolist(), xs.tolist()):
        if visited[sy, sx]:
            continue
        q = deque([(sy, sx)])
        visited[sy, sx] = True
        pixels = []
        while q:
            y, x = q.popleft()
            pixels.append((y, x))
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and mask[ny, nx]:
                    visited[ny, nx] = True
                    q.append((ny, nx))
        if len(pixels) >= min_pixels:
            py = np.array([p[0] for p in pixels])
            px = np.array([p[1] for p in pixels])
            mean_rgb = rgb_arr[py, px].mean(axis=0)
            blobs.append(
                {
                    "area": len(pixels),
                    "color": _nearest_palette_name(mean_rgb),
                    "cy": float(py.mean()),
                    "cx": float(px.mean()),
                }
            )
    return blobs


class PixelHeuristicCVModel(BaseVisionModel):
    """Pure-pixel NumPy/PIL baseline (never accesses ground truth).

    Demonstrates where classical pixel heuristics succeed (clean bar heights,
    color blobs) vs where semantic/OCR/relational reasoning is required.
    """

    name = "pixel-heuristic-cv"
    is_simulated = False
    description = "Classical pixel-only CV baseline (color/blob segmentation; no OCR or semantic binding)."

    def predict(self, task: VisualTask) -> ModelResponse:
        t0 = time.perf_counter()
        with Image.open(task.image_path) as im:
            rgb = im.convert("RGB")
            # Downsample 2x for fast connected-component segmentation
            small = rgb.resize((rgb.width // 2, rgb.height // 2), Image.Resampling.NEAREST)
            arr = np.asarray(small, dtype=np.uint8)

        answer = "unknown"
        if task.family == TaskFamily.VISUAL_COUNTING:
            # Interior frame roughly [22..w-22, 43..h-19] at half scale
            crop = arr[50 : arr.shape[0] - 25, 28 : arr.shape[1] - 28]
            # Saturated / colored foreground pixels (ignore white/near-black outlines)
            max_c = crop.max(axis=-1).astype(np.int16)
            min_c = crop.min(axis=-1).astype(np.int16)
            sat_mask = (max_c - min_c) > 35
            blobs = _find_blobs(sat_mask, crop, min_pixels=20)
            if task.question_type == "exact_count":
                answer = str(len(blobs))
            elif task.question_type == "majority_color" and blobs:
                counts: dict[str, int] = {}
                for b in blobs:
                    counts[b["color"]] = counts.get(b["color"], 0) + 1
                answer = max(counts, key=lambda k: counts[k])
            elif task.question_type == "largest_object_color" and blobs:
                answer = max(blobs, key=lambda b: b["area"])["color"]
            elif task.question_type == "filtered_count" and blobs:
                # Lacks shape recognition; guesses count of matching color
                q_low = task.prompt.lower()
                matched_color = next((c for c, _ in PALETTE if c in q_low), None)
                if matched_color:
                    answer = str(sum(1 for b in blobs if b["color"] == matched_color))
                else:
                    answer = str(max(1, len(blobs) // 3))

        elif task.family == TaskFamily.BAR_CHART and task.question_type in ("tallest_bar", "shortest_bar"):
            # Inspect saturated vertical columns inside plot box
            h, w, _ = arr.shape
            plot = arr[int(h * 0.16) : int(h * 0.84), int(w * 0.12) : int(w * 0.94)]
            max_c = plot.max(axis=-1).astype(np.int16)
            min_c = plot.min(axis=-1).astype(np.int16)
            sat = (max_c - min_c) > 35
            col_heights = sat.sum(axis=0)
            # Group contiguous active x-columns into bars
            bars_x = []
            in_bar = False
            start = 0
            for x, ch in enumerate(col_heights.tolist()):
                if ch > 8 and not in_bar:
                    in_bar = True
                    start = x
                elif ch <= 8 and in_bar:
                    in_bar = False
                    if x - start >= 4:
                        bars_x.append(int(col_heights[start:x].max()))
            if in_bar and len(col_heights) - start >= 4:
                bars_x.append(int(col_heights[start:].max()))

            choices = task.answer_spec.choices
            if bars_x and len(bars_x) == len(choices):
                idx = (
                    max(range(len(bars_x)), key=lambda i: bars_x[i])
                    if task.question_type == "tallest_bar"
                    else min(range(len(bars_x)), key=lambda i: bars_x[i])
                )
                answer = choices[idx]
            elif choices:
                answer = choices[0]

        elif task.family == TaskFamily.LINE_CHART and task.question_type == "trend_direction":
            # Compare centroid y of colored pixels on left vs right half
            h, w, _ = arr.shape
            plot = arr[int(h * 0.18) : int(h * 0.84), int(w * 0.12) : int(w * 0.94)]
            sat = (plot.max(axis=-1).astype(np.int16) - plot.min(axis=-1).astype(np.int16)) > 40
            mid = sat.shape[1] // 2
            ly, _ = np.where(sat[:, :mid])
            ry, _ = np.where(sat[:, mid:])
            if len(ly) > 0 and len(ry) > 0:
                answer = "increasing" if ry.mean() < ly.mean() else "decreasing"
        else:
            # Cannot solve OCR / coordinate / relational queries purely from raw pixels
            if task.answer_spec.choices:
                answer = task.answer_spec.choices[0]
            else:
                answer = "I cannot read the text or relational labels using pixel heuristics alone."

        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        return ModelResponse(
            model_name=self.name,
            raw_text=answer,
            latency_ms=latency_ms,
            is_simulated=False,
        )
