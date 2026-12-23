FROM ghcr.io/astral-sh/uv:0.11.19 AS uv_bin

FROM python:3.13-slim-bookworm AS build
WORKDIR /src

# Build the pinned Pillow security fix from source until patched wheels ship.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libjpeg62-turbo-dev zlib1g-dev libfreetype6-dev libtiff-dev \
    libwebp-dev libopenjp2-7-dev liblcms2-dev libharfbuzz-dev libfribidi-dev && \
    rm -rf /var/lib/apt/lists/*

COPY --from=uv_bin /uv /uvx /usr/local/bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv

RUN --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project

COPY app ./app

FROM python:3.13-slim-bookworm AS runtime
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libjpeg62-turbo zlib1g libfreetype6 libtiff6 libwebp7 libwebpmux3 libwebpdemux2 \
    libopenjp2-7 liblcms2-2 libharfbuzz0b libfribidi0 && \
    rm -rf /var/lib/apt/lists/*

RUN groupadd --system --gid 1001 appgroup && \
    useradd --system --uid 1001 --gid 1001 --home-dir /app --shell /usr/sbin/nologin appuser && \
    mkdir -p /app/data/artifacts && \
    chown -R 1001:1001 /app/data

COPY --from=build --chown=1001:1001 --link /opt/venv /opt/venv
COPY --from=build --chown=1001:1001 --link /src/app /app/app

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN python -c "from PIL import Image, ImageMath, ImageFont, ImageCms, WebPImagePlugin"

USER 1001:1001
EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health/live', timeout=2)"]

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
