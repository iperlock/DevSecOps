# ==============================================================================
# Multi-Stage Hardened Dockerfile for SecDesk HelpDesk Platform
# Compliance: Section 4.1 (Minimal base, non-privileged user, no embedded secrets)
# ==============================================================================

# ------------------------------------------------------------------------------
# Stage 1: Dependency Builder
# ------------------------------------------------------------------------------
FROM python:3.11-alpine AS builder

WORKDIR /build

# Install build dependencies for C-extensions (psycopg2, cryptography)
RUN apk update && apk add --no-cache \
    gcc \
    musl-dev \
    libpq-dev \
    libffi-dev \
    build-base

COPY requirements.txt .

# Install dependencies into isolated local prefix
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ------------------------------------------------------------------------------
# Stage 2: Hardened Runtime Container
# ------------------------------------------------------------------------------
FROM python:3.11-alpine

# Security: Prevent writing bytecode and buffer stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PORT=5000 \
    FLASK_ENV=production \
    SECURITY_PATCH_ENABLED=false

# Install minimal runtime libraries (libpq for postgres, curl for container healthcheck)
RUN apk update && apk add --no-cache \
    libpq \
    curl \
    && rm -rf /var/cache/apk/*

# Create dedicated unprivileged group and user (UID 10001, GID 10001)
RUN addgroup -g 10001 -S secops && \
    adduser -u 10001 -S appuser -G secops -h /home/appuser

# Setup application directory
WORKDIR /app

# Copy installed dependencies from builder stage
COPY --from=builder /install /usr/local

# Copy application source code
COPY --chown=appuser:secops app /app/app
COPY --chown=appuser:secops run.py /app/run.py
COPY --chown=appuser:secops pytest.ini /app/pytest.ini

# Create instance and temporary directories with strict permissions for non-root user
RUN mkdir -p /app/instance /tmp/helpdesk && \
    chown -R appuser:secops /app /tmp/helpdesk && \
    chmod 750 /app && \
    chmod 770 /app/instance /tmp/helpdesk

# Switch to non-privileged user
USER 10001:10001

# Expose internal service port
EXPOSE 5000

# Container liveness health check
HEALTHCHECK --interval=20s --timeout=5s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5000/api/v1/health || exit 1

# Production WSGI application server
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--threads", "2", "--access-logfile", "-", "--error-logfile", "-", "run:app"]
