# ==============================================================================
# Multi-stage hardened image for SecDesk (Section 4.1)
#   - minimal Alpine base, build toolchain only in the builder stage
#   - runs as unprivileged UID/GID 10001, no pip/setuptools in the runtime
#   - no secrets, no .git, no tests/docs (see .dockerignore)
# ==============================================================================

# ---- Stage 1: dependency builder ---------------------------------------------
FROM python:3.12-alpine AS builder

WORKDIR /build
RUN apk add --no-cache gcc musl-dev libpq-dev libffi-dev
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---- Stage 2: runtime -------------------------------------------------------
FROM python:3.12-alpine

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PORT=5000

# Runtime libs only (libpq for PostgreSQL, curl for the healthcheck); upgrade
# OS packages to pick up security fixes; remove pip (not needed at runtime).
RUN apk upgrade --no-cache && \
    apk add --no-cache libpq curl && \
    python -m pip uninstall -y pip && \
    addgroup -g 10001 -S secops && \
    adduser -u 10001 -S -G secops -H -h /nonexistent -s /sbin/nologin appuser

WORKDIR /app
COPY --from=builder /install /usr/local
# Code is owned by root and read-only for the app user (cannot be modified at runtime)
COPY --chown=root:root --chmod=0755 app /app/app
COPY --chown=root:root --chmod=0644 run.py /app/run.py

USER 10001:10001
EXPOSE 5000

HEALTHCHECK --interval=20s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -fsS http://localhost:5000/api/v1/health || exit 1

# One worker per container: Prometheus counters live in-process, so /metrics
# always reflects every request (scale out with replicas, not workers).
# --worker-tmp-dir /tmp works with a read-only root filesystem (tmpfs/emptyDir)
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", \
     "--worker-tmp-dir", "/tmp", "--timeout", "60", "--access-logfile", "-", "--error-logfile", "-", "run:app"]
