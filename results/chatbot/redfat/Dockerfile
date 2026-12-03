FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential g++ gcc make git wget curl ca-certificates \
        python3 xxd zlib1g-dev libcapstone-dev pkg-config file binutils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt
RUN git clone https://github.com/GJDuck/RedFat.git

WORKDIR /opt/RedFat
# build.sh fetches and builds E9Patch, then builds RedFat and libredfat.so
RUN chmod +x build.sh && ./build.sh

ENV PATH=/opt/RedFat:$PATH
CMD ["/bin/bash"]
