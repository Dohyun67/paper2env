FROM python:3.9-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN apt-get update && \
    apt-get install -y --no-install-recommends build-essential git && \
    rm -rf /var/lib/apt/lists/*

COPY . /src
WORKDIR /src

# pyproject.toml's [project] table has no dependencies, so setuptools ignores
# install_requires from setup.py; install runtime deps explicitly.
RUN python -m pip install --upgrade pip && \
    pip install \
        "astor==0.8.1" \
        "graphviz~=0.17" \
        "networkx==3.0" \
        "astunparse==1.6.3" \
        "typed-ast==1.5.4" \
        "typeshed-client==2.2.0" \
        regex \
        setuptools \
        "pycg==0.0.6" && \
    pip install /src && \
    pip install pytest==7.2.2

WORKDIR /work
