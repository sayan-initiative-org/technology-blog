# syntax=docker/dockerfile:1.7

FROM python:3.11-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
RUN pip install --prefix=/install --upgrade pip \
    && pip install --prefix=/install \
        "fastapi>=0.115.0" \
        "uvicorn[standard]>=0.30.0" \
        "sqlalchemy>=2.0.0" \
        "asyncpg>=0.29.0" \
        "greenlet>=3.0.0" \
        "alembic>=1.13.0" \
        "pydantic>=2.7.0" \
        "pydantic-settings>=2.3.0" \
        "python-multipart>=0.0.9" \
        "python-docx>=1.1.0" \
        "pypdf>=4.3.0" \
        "httpx>=0.27.0" \
        "slowapi>=0.1.9" \
        "passlib[bcrypt]>=1.7.4" \
        "python-jose[cryptography]>=3.3.0" \
        "bleach>=6.1.0" \
        "anyio>=4.4.0" \
        "email-validator>=2.1.0" \
        "mistune>=3.0.0" \
        "boto3>=1.34.0" \
        "botocore>=1.34.0"


FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PORT=8000 \
    LOG_LEVEL=ERROR \
    LOG_JSON=true \
    LOG_CONSOLE=false

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl libpq5 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system --gid 1001 app \
    && useradd --system --uid 1001 --gid app --home /app --shell /bin/false app

WORKDIR /app

COPY --from=builder /install /usr/local
COPY app/ ./app/
COPY alembic/ ./alembic/
COPY alembic.ini ./
COPY templates/ ./templates/

RUN chown -R app:app /app

USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl --fail --silent http://127.0.0.1:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
