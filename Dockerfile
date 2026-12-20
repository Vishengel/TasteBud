# The build is plain HTML, CSS and JS, so it runs on the build machine's own platform instead of under arm64 emulation
FROM --platform=$BUILDPLATFORM node:22-slim AS frontend

WORKDIR /frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:0.7.19 /uv /uvx /bin/

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

# Copy only what the app needs
COPY base_config.py base_config.py
COPY src/ src/

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH="/app:/app/src"

WORKDIR /app

RUN useradd --create-home --uid 10001 appuser

COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /app/base_config.py /app/base_config.py
COPY --from=builder /app/src /app/src
# interface/frontend.py serves this folder
COPY --from=frontend /frontend/dist /app/frontend/dist

# Volumes mount over these; a new named volume takes over their owner, so the app can write its caches and tokens
RUN mkdir -p /app/cache /app/data && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["python3", "/app/src/main.py"]