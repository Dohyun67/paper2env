FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        build-essential \
        xxd \
        markdown \
        zlib1g-dev \
        libelf-dev \
        libzstd-dev \
        liblzma-dev \
        libbz2-dev \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY . /src
WORKDIR /src

RUN chmod +x build.sh && ./build.sh

ENV PATH=/src:$PATH
