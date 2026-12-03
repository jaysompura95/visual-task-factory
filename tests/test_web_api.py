from pathlib import Path
from starlette.testclient import TestClient

from visual_task_factory.web.app import create_app


def test_web_api_flow(tmp_path: Path):
    app = create_app(work_dir=tmp_path / "web")
    client = TestClient(app)

    r_idx = client.get("/")
    assert r_idx.status_code == 200
    assert "Visual Task Factory" in r_idx.text

    r_meta = client.get("/api/meta")
    assert r_meta.status_code == 200
    meta = r_meta.json()
    assert len(meta["generators"]) == 5

    r_gen = client.post(
        "/api/tasks/generate",
        json={"family": "bar_chart", "difficulty": "easy", "seed": 42, "question_type": "tallest_bar"},
    )
    assert r_gen.status_code == 200
    task = r_gen.json()
    assert task["integrity"]["passed"] is True

    r_img = client.get(task["image_url"])
    assert r_img.status_code == 200
    assert r_img.headers["content-type"] == "image/png"

    r_ver = client.post(
        "/api/verify-answer",
        json={"task_id": task["task_id"], "model_name": "manual-probe", "raw_answer": str(task["answer_spec"]["expected"])},
    )
    assert r_ver.status_code == 200
    assert r_ver.json()["is_correct"] is True

    r_eval = client.post(
        "/api/eval/run",
        json={
            "families": ["bar_chart", "visual_counting"],
            "difficulties": ["easy", "medium"],
            "tasks_per_combo": 1,
            "models": ["sim-vlm-frontier", "pixel-heuristic-cv"],
        },
    )
    assert r_eval.status_code == 200
    rep = r_eval.json()
    assert rep["total_tasks"] == 4
    assert len(rep["models"]) == 2
