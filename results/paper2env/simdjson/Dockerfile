FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && \
    apt-get install -y --no-install-recommends build-essential cmake ca-certificates && \
    rm -rf /var/lib/apt/lists/*

COPY . /src
WORKDIR /src

RUN cmake -S /src -B /src/build -DCMAKE_BUILD_TYPE=Release && \
    cmake --build /src/build -j"$(nproc)" && \
    cmake --install /src/build

WORKDIR /src
