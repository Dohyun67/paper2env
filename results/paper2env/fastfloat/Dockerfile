FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
 && apt-get install -y --no-install-recommends g++ make cmake ca-certificates \
 && rm -rf /var/lib/apt/lists/*

COPY . /src
WORKDIR /src

# Header-only library: configure and install the headers and CMake package files (tests/benchmarks off, no network needed).
RUN cmake -S /src -B /tmp/build -DCMAKE_BUILD_TYPE=Release -DFASTFLOAT_TEST=OFF -DFASTFLOAT_BENCHMARKS=OFF \
 && cmake --install /tmp/build \
 && rm -rf /tmp/build

CMD ["/bin/bash"]
