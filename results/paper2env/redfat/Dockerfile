FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential g++ gcc make wget unzip xxd zlib1g-dev python3 ca-certificates file \
    && rm -rf /var/lib/apt/lists/*

COPY . /src
WORKDIR /src

# build.sh fetches pinned e9patch and libredfat commits from GitHub, then builds everything
RUN chmod +x build.sh && ./build.sh

ENV LD_LIBRARY_PATH=/src
WORKDIR /src
