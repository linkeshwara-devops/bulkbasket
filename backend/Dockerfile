# ─────────────────────────────────────────────────────────────
# BulkBasket Backend - Multi-stage Dockerfile
# Stage 1: builder  →  Stage 2: production image
# ─────────────────────────────────────────────────────────────

# ── Stage 1: Dependency builder ──────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /build

# Install build tools needed for some Python packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip \
    && pip wheel --no-cache-dir --no-deps --wheel-dir /build/wheels -r requirements.txt


# ── Stage 2: Production image ────────────────────────────────
FROM python:3.12-slim AS production

# Non-root user for security
RUN groupadd -r bulkbasket && useradd -r -g bulkbasket bulkbasket

WORKDIR /app

# Runtime system deps only
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy pre-built wheels from builder stage and install
COPY --from=builder /build/wheels /wheels
RUN pip install --no-cache /wheels/*

# Copy application source
COPY --chown=bulkbasket:bulkbasket . .

# Create directory for SQLite db and logs
RUN mkdir -p /app/instance /app/logs \
    && chown -R bulkbasket:bulkbasket /app/instance /app/logs

USER bulkbasket

# Expose metrics and API port
EXPOSE 5000

# Environment defaults (override via docker-compose or k8s secrets)
ENV FLASK_ENV=production \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    GUNICORN_WORKERS=4 \
    GUNICORN_THREADS=2

# Healthcheck using the /api/health/ endpoint
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:5000/api/health/ || exit 1

# Entrypoint: init DB then start gunicorn
CMD ["sh", "-c", "flask create-db && gunicorn \
    --bind 0.0.0.0:5000 \
    --workers ${GUNICORN_WORKERS} \
    --threads ${GUNICORN_THREADS} \
    --worker-class gthread \
    --timeout 120 \
    --access-logfile - \
    --error-logfile - \
    --log-level info \
    run:app"]
