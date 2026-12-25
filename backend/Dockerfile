FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1
ENV HF_HOME=/app/model_cache
ENV TOKENIZERS_PARALLELISM=false
ENV OMP_NUM_THREADS=2

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    libgomp1 \
    libpq5 \
    ca-certificates && \
    rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /app/backend/requirements.txt

RUN python -m pip install --upgrade pip

# Install CPU-only PyTorch
ARG TORCH_VERSION=2.15.0

RUN python -m pip install \
    "torch==${TORCH_VERSION}" \
    --index-url https://download.pytorch.org/whl/cpu

# Install remaining application dependencies
RUN python -m pip install \
    -r /app/backend/requirements.txt && \
    python -m pip check

# Copy application source code
COPY backend/ /app/backend/
COPY scripts/ /app/scripts/

# Create non-root application user
RUN useradd --create-home appuser && \
    mkdir -p /app/model_cache && \
    chown -R appuser:appuser /app/model_cache

USER appuser

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]