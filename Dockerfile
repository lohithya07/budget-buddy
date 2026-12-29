# Budget Buddy — one container that serves the React app and the FastAPI API.
#
#   docker build -t budget-buddy .
#   docker run -p 8000:8000 -e SARVAM_API_KEY=sk_... budget-buddy
#   open http://localhost:8000
#
# On Render / Railway, set the same image and they pass $PORT in.

# ---- Stage 1: build the React frontend ------------------------------------
FROM node:20-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# ---- Stage 2: Python backend serves the API and the built frontend --------
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY backend/requirements.txt backend/requirements.txt
RUN pip install -r backend/requirements.txt

COPY backend/ backend/
COPY --from=frontend /app/frontend/dist frontend/dist

WORKDIR /app/backend

EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
