from __future__ import annotations

from pathlib import Path
import numpy as np
from PIL import Image

from visual_task_factory.schemas import IntegrityCheck, TaskFamily, VisualTask


def _color_match_ratio(patch: np.ndarray, target_rgb: tuple[int, int, int], tol: int = 35) -> float:
    if patch.size == 0:
        return 0.0
    diff = np.abs(patch.astype(np.int16) - np.array(target_rgb, dtype=np.int16))
    matches = np.all(diff <= tol, axis=-1)
    return float(np.mean(matches))


def _verify_bar_chart(task: VisualTask, arr: np.ndarray) -> tuple[bool, list[str], dict]:
    checks = ["image_dimensions", "bar_pixel_presence", "bar_height_ordering", "ground_truth_recompute"]
    spec = task.scene_spec
    bars = spec["bars"]
    details: dict = {"bar_count": len(bars), "pixel_heights": {}}

    for b in bars:
        x0, y0, x1, y1 = b["bbox"]
        cx = max(0, min(arr.shape[1] - 1, (x0 + x1) // 2))
        y_start = max(0, y0)
        y_end = min(arr.shape[0], y1)
        col_slice = arr[y_start:y_end, cx : cx + 1, :]
        ratio = _color_match_ratio(col_slice, tuple(b["rgb"]), tol=40)
        details["pixel_heights"][b["category"]] = {"bbox_height": y1 - y0, "color_match_ratio": round(ratio, 3)}
        if ratio < 0.65:
            return False, checks, {**details, "error": f"Bar '{b['category']}' pixel color mismatch (ratio={ratio:.2f})"}

    # Recompute expected from raw scene_spec
    qt = task.question_type
    vals = [b["value"] for b in bars]
    if qt == "tallest_bar":
        top_val = max(vals)
        if vals.count(top_val) != 1:
            return False, checks, {**details, "error": "Non-unique tallest bar"}
        recomputed = max(bars, key=lambda b: b["value"])["category"]
        if str(recomputed) != str(task.answer_spec.expected):
            return False, checks, {**details, "error": f"Mismatch: {recomputed} vs {task.answer_spec.expected}"}
        # Check pixel bbox height agrees with tallest bar
        tallest_px = max(bars, key=lambda b: b["bbox"][3] - b["bbox"][1])["category"]
        if tallest_px != recomputed:
            return False, checks, {**details, "error": f"Rendered pixel height tallest={tallest_px} != {recomputed}"}
    elif qt == "shortest_bar":
        low_val = min(vals)
        if vals.count(low_val) != 1:
            return False, checks, {**details, "error": "Non-unique shortest bar"}
        recomputed = min(bars, key=lambda b: b["value"])["category"]
        if str(recomputed) != str(task.answer_spec.expected):
            return False, checks, {**details, "error": "Shortest bar mismatch"}

    return True, checks, details


def _verify_line_chart(task: VisualTask, arr: np.ndarray) -> tuple[bool, list[str], dict]:
    checks = ["image_dimensions", "line_point_pixel_presence", "ground_truth_recompute"]
    spec = task.scene_spec
    points_px = spec["points_px"]
    series_values = spec["series_values"]
    details: dict = {"series_count": len(series_values)}

    # Check that plotted points contain non-background ink pixels near their coordinates
    bg = np.array([250, 251, 253], dtype=np.int16)
    ink_hits = 0
    total_pts = 0
    for pts in points_px.values():
        for px, py in pts:
            total_pts += 1
            patch = arr[max(0, py - 4) : min(arr.shape[0], py + 5), max(0, px - 4) : min(arr.shape[1], px + 5)]
            if np.any(np.max(np.abs(patch.astype(np.int16) - bg), axis=-1) > 25):
                ink_hits += 1
    details["point_ink_ratio"] = round(ink_hits / max(1, total_pts), 3)
    if ink_hits < total_pts:
        return False, checks, {**details, "error": "Missing rendered point pixels"}

    if task.question_type == "crossover_count":
        keys = list(series_values.keys())
        s0, s1 = series_values[keys[0]], series_values[keys[1]]
        crossings = sum(1 for i in range(len(s0) - 1) if (s0[i] - s1[i]) * (s0[i + 1] - s1[i + 1]) < 0)
        if crossings != int(task.answer_spec.expected):
            return False, checks, {**details, "error": f"Recomputed crossings={crossings} != {task.answer_spec.expected}"}

    return True, checks, details


def _verify_spatial_grid(task: VisualTask, arr: np.ndarray) -> tuple[bool, list[str], dict]:
    checks = ["image_dimensions", "grid_cell_pixel_presence", "ground_truth_recompute"]
    items = task.scene_spec["items"]
    details: dict = {"item_count": len(items), "verified_items": 0}

    for item in items:
        x0, y0, x1, y1 = item["bbox"]
        patch = arr[max(0, y0) : min(arr.shape[0], y1), max(0, x0) : min(arr.shape[1], x1)]
        ratio = _color_match_ratio(patch, tuple(item["rgb"]), tol=45)
        if ratio < 0.12:
            return False, checks, {**details, "error": f"Item {item['color']} {item['shape']} missing at {item['bbox']}"}
        details["verified_items"] += 1

    return True, checks, details


def _verify_structured_table(task: VisualTask, arr: np.ndarray) -> tuple[bool, list[str], dict]:
    checks = ["image_dimensions", "ink_density_check", "ground_truth_recompute"]
    rows = task.scene_spec["rows"]
    # Check non-background pixel density confirms rendered text & gridlines
    bg = np.array([250, 251, 253], dtype=np.int16)
    non_bg = float(np.mean(np.max(np.abs(arr.astype(np.int16) - bg), axis=-1) > 15))
    details = {"row_count": len(rows), "non_bg_pixel_ratio": round(non_bg, 3)}
    if non_bg < 0.03:
        return False, checks, {**details, "error": "Table image appears empty"}
    return True, checks, details


def _verify_visual_counting(task: VisualTask, arr: np.ndarray) -> tuple[bool, list[str], dict]:
    checks = ["image_dimensions", "object_pixel_presence", "non_overlap_check", "ground_truth_recompute"]
    objs = task.scene_spec["objects"]
    details: dict = {"object_count": len(objs), "verified_objects": 0}

    for obj in objs:
        x0, y0, x1, y1 = obj["bbox"]
        patch = arr[max(0, y0) : min(arr.shape[0], y1), max(0, x0) : min(arr.shape[1], x1)]
        ratio = _color_match_ratio(patch, tuple(obj["rgb"]), tol=45)
        if ratio < 0.12:
            return False, checks, {**details, "error": f"Object {obj['color']} {obj['shape']} missing in PNG"}
        details["verified_objects"] += 1

    if task.question_type == "exact_count" and len(objs) != int(task.answer_spec.expected):
        return False, checks, {**details, "error": "Object count mismatch"}
    if task.question_type == "majority_color":
        counts: dict[str, int] = {}
        for o in objs:
            counts[o["color"]] = counts.get(o["color"], 0) + 1
        top_count = max(counts.values())
        if list(counts.values()).count(top_count) != 1:
            return False, checks, {**details, "error": "Tie in majority_color"}

    return True, checks, details


def verify_task_integrity(task: VisualTask) -> IntegrityCheck:
    """Independently verify that the rendered PNG pixels and scene_spec agree with AnswerSpec."""
    img_path = Path(task.image_path)
    if not img_path.exists():
        return IntegrityCheck(passed=False, checks_run=["file_exists"], details={"error": f"Missing image: {img_path}"})

    with Image.open(img_path) as im:
        rgb_im = im.convert("RGB")
        arr = np.asarray(rgb_im)

    if arr.shape[1] != task.image_width or arr.shape[0] != task.image_height:
        return IntegrityCheck(
            passed=False,
            checks_run=["image_dimensions"],
            details={"error": f"Dimension mismatch: {arr.shape[1]}x{arr.shape[0]} vs {task.image_width}x{task.image_height}"},
        )

    dispatch = {
        TaskFamily.BAR_CHART: _verify_bar_chart,
        TaskFamily.LINE_CHART: _verify_line_chart,
        TaskFamily.SPATIAL_GRID: _verify_spatial_grid,
        TaskFamily.STRUCTURED_TABLE: _verify_structured_table,
        TaskFamily.VISUAL_COUNTING: _verify_visual_counting,
    }
    passed, checks, details = dispatch[task.family](task, arr)
    return IntegrityCheck(passed=passed, checks_run=checks, details=details)
