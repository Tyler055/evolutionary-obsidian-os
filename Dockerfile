# Multi-stage build for ObsidianOS production deployment
FROM python:3.11-slim as base

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Create non-root user for security
RUN groupadd -r obsidian && useradd -r -g obsidian obsidian

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libc6-dev \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install Python dependencies
COPY setup.py ./
COPY src/ ./src/
RUN pip install -e .

# Production stage
FROM base as production

# Copy application code
COPY --chown=obsidian:obsidian . .

# Create necessary directories
RUN mkdir -p /app/logs /app/data /app/config && \
    chown -R obsidian:obsidian /app

# Switch to non-root user
USER obsidian

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "from obsidian_os.utils.system_monitor import SystemMonitor; SystemMonitor().health_check()" || exit 1

# Expose ports
EXPOSE 8080 8443 9090

# Default command
CMD ["python", "-m", "obsidian_os.core.system_integration"]