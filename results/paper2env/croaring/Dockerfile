FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && \
    apt-get install -y --no-install-recommends build-essential cmake ca-certificates && \
    rm -rf /var/lib/apt/lists/*

COPY . /src
WORKDIR /src

# Build and install only the library (tests/benchmarks off, CPM off so nothing is fetched)
RUN cmake -S /src -B /build \
      -DCMAKE_BUILD_TYPE=Release \
      -DENABLE_ROARING_TESTS=OFF \
      -DROARING_USE_CPM=OFF \
      -DCMAKE_INSTALL_PREFIX=/usr/local \
      -DCMAKE_INSTALL_LIBDIR=lib && \
    cmake --build /build -j"$(nproc)" && \
    cmake --install /build && \
    ldconfig

WORKDIR /tmp
