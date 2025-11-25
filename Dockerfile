# Multi-stage build for RegSight Watcher
FROM python:3.11-slim AS builder

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    POETRY_VERSION=1.8.0 \
    POETRY_HOME=/opt/poetry \
    POETRY_NO_INTERACTION=1 \
    POETRY_VIRTUALENVS_IN_PROJECT=true

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN curl -sSL https://install.python-poetry.org | python3 - && \
    ln -s /opt/poetry/bin/poetry /usr/local/bin/poetry

# Set working directory
WORKDIR /app

# Copy dependency files
COPY pyproject.toml poetry.lock ./

# Install dependencies (without dev dependencies)
RUN poetry install --only main --no-root --no-directory

# --- Final stage ---
FROM python:3.11-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH" \
    STORAGE_PATH=/app/storage/snapshots

# Install runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN useradd -m -u 1000 regsight && \
    mkdir -p /app && \
    chown -R regsight:regsight /app

# Set working directory
WORKDIR /app

# Copy virtual environment from builder
COPY --from=builder --chown=regsight:regsight /app/.venv /app/.venv

# Copy application code
COPY --chown=regsight:regsight . .

# Install the package itself (now that we have the source code)
# This needs to run as root before switching to regsight user
RUN /app/.venv/bin/pip install --no-deps -e .

# Create storage directory with proper permissions
RUN mkdir -p /app/storage/snapshots /app/storage/diffs && \
    chown -R regsight:regsight /app/storage

# Switch to non-root user
USER regsight

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Run database migrations and start the application
CMD alembic upgrade head && \
    uvicorn src.regsight.web.app:app --host 0.0.0.0 --port 8000 --workers 4
