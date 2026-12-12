# Boîte à outils — image de l'appli Streamlit (même image sur le PC et le homelab).
FROM python:3.12-slim

# OpenCV (organisation des fonds d'écran) charge libGL et GLib au chargement.
# ffmpeg n'est pas installé : il est embarqué par imageio-ffmpeg et PyAV.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

RUN useradd --uid 1000 --create-home app
WORKDIR /app

# Dépendances d'abord (couche en cache tant que le lock ne change pas).
COPY pyproject.toml uv.lock .python-version ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

COPY . .
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev \
    && mkdir -p /app/data \
    && chown -R app:app /app/data

# Tout ce que l'appli écrit d'elle-même va dans /app/data (volume) : modèles
# de voix, de traduction et de transcription, caches Hugging Face / yt-dlp.
ENV OUTILS_TTS_DIR=/app/data/modeles/kokoro \
    OUTILS_TRADUCTION_DIR=/app/data/modeles/nllb \
    OUTILS_TRANSCRIPTION_DIR=/app/data/modeles/whisper \
    XDG_CACHE_HOME=/app/data/cache \
    HF_HOME=/app/data/cache/huggingface

USER app
VOLUME ["/app/data"]
EXPOSE 8014

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8014/_stcore/health', timeout=4)" || exit 1

CMD ["streamlit", "run", "app.py", \
     "--server.address=0.0.0.0", "--server.port=8014", "--server.headless=true", \
     "--browser.gatherUsageStats=false"]
