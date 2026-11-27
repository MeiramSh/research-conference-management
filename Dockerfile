# Requirement 0.3, 3.3 — Containerized FastAPI application deployment image.
FROM python:3.13-slim

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

COPY app ./app
COPY seed.py demo.py ./

ENV PATH="/app/.venv/bin:$PATH"
ENV PORT=8000

EXPOSE 8000

# Requirement 0.3, 3.3 — Serve FastAPI application on 0.0.0.0:8000.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
