# Multi-stage Dockerfile for Corporate Travel Intelligence Platform

# --- Stage 1: Build React Frontend ---
FROM node:20-alpine AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# --- Stage 2: Python Backend Production Image ---
FROM python:3.11-slim
WORKDIR /app

# Install system runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend codebase, datasets, and Power BI assets
COPY backend/ ./backend/
COPY datasets/ ./datasets/
COPY powerbi/ ./powerbi/
# Copy frontend production build to dist
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

ENV PORT=8000
ENV ENV=production
ENV JWT_SECRET_KEY=corporate_travel_analytics_secure_jwt_secret_key_production_2026_enterprise
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:${PORT:-8000}/health || exit 1

CMD ["python", "backend/main.py"]
