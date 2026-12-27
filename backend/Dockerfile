# Dockerfile - Builds non-root Python 3.12 backend image using uv.
FROM python:3.12.14-slim

COPY --from=ghcr.io/astral-sh/uv:0.12.19 /uv /usr/local/bin/uv

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY . .
RUN useradd --create-home --shell /usr/sbin/nologin arvo && chown -R arvo:arvo /app
USER arvo

EXPOSE 8000
CMD ["uv", "run", "--no-sync", "python", "manage.py", "check"]
