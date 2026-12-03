FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN apt-get update && \
    apt-get install -y --no-install-recommends git build-essential ca-certificates && \
    rm -rf /var/lib/apt/lists/*

COPY . /src
WORKDIR /src

# requirements.txt includes swebench from a public git URL (needs network at build time only)
RUN pip install --upgrade pip && pip install -r requirements.txt

ENV PYTHONPATH=/src
