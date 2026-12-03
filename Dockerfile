FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

COPY pyproject.toml README.md LICENSE ./
COPY src ./src
COPY tests ./tests
COPY scripts ./scripts
COPY examples ./examples
COPY sample_outputs ./sample_outputs

RUN pip install --no-cache-dir ".[dev]"

EXPOSE 8000

CMD ["python", "-m", "visual_task_factory", "serve", "--host", "0.0.0.0", "--port", "8000"]
