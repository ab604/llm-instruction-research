# Pinned so that every arm meets the same agent. Rebuild on purpose, not by drift.
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim
ARG CLAUDE_VERSION=2.1.357
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl git ripgrep \
 && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL https://claude.ai/install.sh -o /tmp/install.sh \
 && HOME=/opt/agent bash /tmp/install.sh "$CLAUDE_VERSION" \
 && cp -L /opt/agent/.local/bin/claude /usr/local/bin/claude \
 && chmod 755 /usr/local/bin/claude \
 && rm -rf /opt/agent /tmp/install.sh
ENV DISABLE_AUTOUPDATER=1 UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy
WORKDIR /work
