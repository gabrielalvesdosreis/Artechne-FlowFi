FROM node:22-alpine AS frontend-builder

WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build


FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/backend/.venv/bin:$PATH" \
    ORGANIZZE_ENV=production \
    ORGANIZZE_APP_HOST=0.0.0.0 \
    ORGANIZZE_APP_PORT=8000 \
    ORGANIZZE_DATABASE_PATH=/app/data/finance.db \
    ORGANIZZE_BACKUP_DIR=/app/data/backups \
    ORGANIZZE_FRONTEND_DIST_DIR=/app/frontend/dist

COPY --from=ghcr.io/astral-sh/uv:0.7.12 /uv /uvx /bin/

WORKDIR /app/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY backend/ ./
COPY --from=frontend-builder /app/frontend/dist /app/frontend/dist
COPY scripts/docker_entrypoint.py /app/scripts/docker_entrypoint.py

RUN groupadd --system appgroup \
    && useradd --system --gid appgroup --home-dir /app --no-create-home appuser \
    && mkdir -p /app/data/backups \
    && chown -R appuser:appgroup /app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3)" || exit 1

ENTRYPOINT ["python", "/app/scripts/docker_entrypoint.py"]
