FROM ubuntu:20.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
        git ca-certificates build-essential gcc g++ make \
        python3 python3-pip python3-venv python3-dev \
    && rm -rf /var/lib/apt/lists/*

RUN git clone https://github.com/HexHive/retrowrite /opt/retrowrite

WORKDIR /opt/retrowrite

RUN (git submodule update --init --recursive || true) \
    && pip3 install --no-cache-dir --upgrade pip \
    && pip3 install --no-cache-dir -r requirements.txt

ENV PATH="/opt/retrowrite:${PATH}"

CMD ["/bin/bash"]
