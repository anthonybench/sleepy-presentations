# syntax=docker/dockerfile:1.7
# SleepyPresentations: talk into a microphone, get back a Manim video in sync with what you said.
#
#   docker compose up            # see README.md → Docker
#
ARG PYTHON_VERSION=3.12

# ---------------------------------------------------------------- build ---
# Compilers and -dev headers live only here (pycairo / manimpango may build from source).
FROM python:${PYTHON_VERSION}-slim-bookworm AS build
RUN apt-get update \
 && apt-get install -y --no-install-recommends build-essential pkg-config libcairo2-dev libpango1.0-dev \
 && rm -rf /var/lib/apt/lists/*
RUN python -m venv /opt/venv
ENV PATH=/opt/venv/bin:$PATH PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
COPY requirements.txt /tmp/requirements.txt
RUN pip install -r /tmp/requirements.txt

# -------------------------------------------------------------- runtime ---
FROM python:${PYTHON_VERSION}-slim-bookworm
LABEL org.opencontainers.image.title="SleepyPresentations" \
      org.opencontainers.image.description="Talk into a microphone. Get back a Manim video whose visuals land in sync with what you said." \
      org.opencontainers.image.source="https://github.com/anthonybench/sleepy-presentations"

# ffmpeg: audio + video plumbing · cairo/pango: Manim's text and drawing · librsvg: SVG brand
# logos in the video footer · fontconfig + Inter: the default font for UI-matched video text
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      ffmpeg libcairo2 libpango-1.0-0 libpangocairo-1.0-0 libpangoft2-1.0-0 \
      librsvg2-bin fontconfig fonts-inter \
 && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --uid 1000 app
COPY --from=build /opt/venv /opt/venv
# The Agent SDK ships its own Claude Code CLI; expose it as `claude` (for `claude setup-token`/`login`).
RUN ln -s "$(echo /opt/venv/lib/python*/site-packages/claude_agent_sdk/_bundled/claude)" /usr/local/bin/claude

WORKDIR /app
COPY --chown=app:app . .
RUN mkdir -p /app/data/presentations /app/.cache /home/app/.claude /home/app/.cache/huggingface \
 && chown app:app /app && chown -R app:app /app/data /app/.cache /home/app

ENV PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=5050 \
    CLAUDE_CONFIG_DIR=/home/app/.claude \
    HF_HOME=/home/app/.cache/huggingface

USER app
EXPOSE 5050
# Recordings + videos · the growing knowledge library · Claude login · Whisper model cache
VOLUME ["/app/data", "/app/knowledge_library", "/home/app/.claude", "/home/app/.cache/huggingface"]

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT', '5050') + '/', timeout=4)"

CMD ["python", "app.py"]
