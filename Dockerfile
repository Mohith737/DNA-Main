# Multi-stage build: bundle FastAPI server and Vite client in one image

FROM node:22-alpine AS client-builder
WORKDIR /client
COPY client/package*.json ./
RUN npm ci --legacy-peer-deps
COPY client/ .
RUN npm run build

FROM python:3.12-slim AS app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY server/pyproject.toml server/uv.lock ./
RUN pip install --no-cache-dir uv \
    && uv sync --frozen

COPY server/ .
COPY --from=client-builder /client/dist ./app/frontend-dist

EXPOSE 8080
CMD ["sh", "-c", "uv run uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
