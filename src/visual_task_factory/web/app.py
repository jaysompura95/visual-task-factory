from __future__ import annotations

import os
from pathlib import Path
from starlette.applications import Starlette
from starlette.responses import FileResponse, HTMLResponse, JSONResponse
from starlette.routing import Route

from visual_task_factory.eval.report import report_to_markdown
from visual_task_factory.eval.runner import run_evaluation
from visual_task_factory.eval.suite import generate_benchmark_suite
from visual_task_factory.generators.registry import get_generator, list_generators
from visual_task_factory.models.registry import list_builtin_models, resolve_model
from visual_task_factory.schemas import Difficulty, ModelResponse, TaskFamily, VisualTask
from visual_task_factory.verifiers.integrity import verify_task_integrity
from visual_task_factory.verifiers.response import verify_response


def create_app(work_dir: Path | None = None) -> Starlette:
    runtime_dir = (work_dir or Path.cwd() / "outputs" / "web_runtime").resolve()
    images_dir = runtime_dir / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    static_html = Path(__file__).parent / "static" / "index.html"

    task_cache: dict[str, VisualTask] = {}

    async def index(_request):
        return HTMLResponse(static_html.read_text(encoding="utf-8"))

    async def api_meta(_request):
        return JSONResponse(
            {
                "generators": list_generators(),
                "difficulties": [d.value for d in Difficulty],
                "builtin_models": list_builtin_models(),
                "env_keys": {
                    "gemini": bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")),
                    "openai": bool(os.environ.get("OPENAI_API_KEY")),
                },
            }
        )

    async def api_generate_task(request):
        body = await request.json()
        family = TaskFamily(body.get("family", "bar_chart"))
        difficulty = Difficulty(body.get("difficulty", "medium"))
        seed = int(body.get("seed", 42))
        q_type = body.get("question_type") or None

        gen = get_generator(family)
        task = gen.generate(output_dir=images_dir, seed=seed, difficulty=difficulty, question_type=q_type)
        task.integrity = verify_task_integrity(task)
        task_cache[task.task_id] = task

        payload = task.model_dump()
        payload["image_url"] = f"/api/images/{Path(task.image_path).name}"
        return JSONResponse(payload)

    async def api_verify_answer(request):
        body = await request.json()
        task_id = body.get("task_id", "")
        raw_answer = str(body.get("raw_answer", ""))
        model_name = str(body.get("model_name", "manual-probe"))

        task = task_cache.get(task_id)
        if not task:
            return JSONResponse({"error": f"Unknown task_id '{task_id}'. Generate a task first."}, status_code=404)

        if model_name.startswith(("gemini:", "openai:")) or model_name in ("pixel-heuristic-cv", "sim-vlm-frontier", "sim-vlm-light"):
            model = resolve_model(
                model_name,
                gemini_api_key=body.get("gemini_api_key") or None,
                openai_api_key=body.get("openai_api_key") or None,
                openai_base_url=body.get("openai_base_url") or None,
            )
            resp = model.predict(task)
        else:
            resp = ModelResponse(model_name=model_name, raw_text=raw_answer, latency_ms=0.0, is_simulated=False)

        verdict = verify_response(task, resp)
        return JSONResponse(verdict.model_dump())

    async def api_run_eval(request):
        body = await request.json()
        fam_raw = body.get("families") or [f.value for f in TaskFamily]
        diff_raw = body.get("difficulties") or ["easy", "medium", "hard"]
        per_combo = max(1, min(5, int(body.get("tasks_per_combo", 2))))
        base_seed = int(body.get("base_seed", 100))
        model_specs = body.get("models") or ["sim-vlm-frontier", "sim-vlm-light", "pixel-heuristic-cv"]

        families = [TaskFamily(f) for f in fam_raw]
        difficulties = [Difficulty(d) for d in diff_raw]

        suite_dir = runtime_dir / "suite"
        tasks = generate_benchmark_suite(
            output_dir=suite_dir,
            families=families,
            difficulties=difficulties,
            tasks_per_combo=per_combo,
            base_seed=base_seed,
            verify_integrity=True,
        )
        # Copy/reference images inside images_dir via direct serve or suite/images
        image_urls: dict[str, str] = {}
        prompts_map: dict[str, str] = {}
        for t in tasks:
            task_cache[t.task_id] = t
            fname = Path(t.image_path).name
            # Ensure accessible from /api/images/
            target = images_dir / fname
            if Path(t.image_path).resolve() != target.resolve():
                target.write_bytes(Path(t.image_path).read_bytes())
            image_urls[t.task_id] = f"/api/images/{fname}"
            prompts_map[t.task_id] = t.prompt

        models = [
            resolve_model(
                spec,
                gemini_api_key=body.get("gemini_api_key") or None,
                openai_api_key=body.get("openai_api_key") or None,
                openai_base_url=body.get("openai_base_url") or None,
            )
            for spec in model_specs
        ]
        report = run_evaluation(tasks, models)
        payload = report.model_dump()
        payload["image_urls"] = image_urls
        payload["prompts"] = prompts_map
        payload["markdown_report"] = report_to_markdown(report)
        return JSONResponse(payload)

    async def api_image(request):
        filename = Path(request.path_params["filename"]).name
        file_path = images_dir / filename
        if not file_path.exists():
            return JSONResponse({"error": "Image not found"}, status_code=404)
        return FileResponse(file_path, media_type="image/png")

    routes = [
        Route("/", index, methods=["GET"]),
        Route("/api/meta", api_meta, methods=["GET"]),
        Route("/api/tasks/generate", api_generate_task, methods=["POST"]),
        Route("/api/verify-answer", api_verify_answer, methods=["POST"]),
        Route("/api/eval/run", api_run_eval, methods=["POST"]),
        Route("/api/images/{filename:str}", api_image, methods=["GET"]),
    ]
    return Starlette(routes=routes)


app = create_app()
