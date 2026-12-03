FROM python:3.12-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PYTHON=/usr/local/bin/python3 \
    UV_PROJECT_ENVIRONMENT=/app

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*

RUN pip install uv

COPY . /src
WORKDIR /src

# Install slither and locked dependencies into /app (non-editable, no dev deps)
RUN uv sync --locked --no-dev --no-editable

ENV PATH="/app/bin:${PATH}"

# Pre-install a pinned solc at build time so that runtime needs no network
RUN solc-select use 0.8.19 --always-install \
    && solc --version

WORKDIR /work
CMD ["/bin/bash"]
