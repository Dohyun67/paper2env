FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential g++ gcc make git ca-certificates xxd zlib1g-dev \
        python3 libcapstone-dev file binutils coreutils \
    && rm -rf /var/lib/apt/lists/*

RUN git clone --depth 1 https://github.com/GJDuck/e9patch.git /opt/e9patch

WORKDIR /opt/e9patch

RUN ./build.sh

ENV PATH="/opt/e9patch:${PATH}"

CMD ["/bin/bash"]
