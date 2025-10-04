# Multi-stage Docker build for VectorVest AutoTrader
FROM python:3.11-slim as builder

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    POETRY_NO_INTERACTION=1 \
    POETRY_VENV_IN_PROJECT=1 \
    POETRY_CACHE_DIR=/tmp/poetry_cache

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN pip install poetry

# Set work directory
WORKDIR /app

# Copy poetry files
COPY pyproject.toml poetry.lock* ./

# Install dependencies
RUN poetry install --without dev && rm -rf $POETRY_CACHE_DIR

# Production stage
FROM python:3.11-slim as production

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

# Create non-root user
RUN groupadd --gid 1000 autotrader && \
    useradd --uid 1000 --gid autotrader --shell /bin/bash --create-home autotrader

# Set work directory
WORKDIR /app

# Copy virtual environment from builder stage
COPY --from=builder --chown=autotrader:autotrader /app/.venv /app/.venv

# Copy application code
COPY --chown=autotrader:autotrader . .

# Create necessary directories
RUN mkdir -p /app/logs /app/data && \
    chown -R autotrader:autotrader /app/logs /app/data

# Switch to non-root user
USER autotrader

# Set the Python path
ENV PYTHONPATH=/app

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "from vectorvest_autotrader.config import Config; Config.validate()" || exit 1

# Default command
CMD ["python", "-m", "vectorvest_autotrader.main"]