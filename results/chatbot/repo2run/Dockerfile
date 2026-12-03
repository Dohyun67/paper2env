FROM python:3.10

ENV DEBIAN_FRONTEND=noninteractive
ENV PIP_NO_CACHE_DIR=1

# git to fetch the source; docker CLI because Repo2Run drives Docker containers (needs host socket mounted at run time)
RUN apt-get update && \
    apt-get install -y --no-install-recommends git curl ca-certificates docker.io && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /opt
RUN git clone https://github.com/bytedance/Repo2Run.git /opt/Repo2Run

WORKDIR /opt/Repo2Run

RUN pip install --upgrade pip && \
    if [ -f requirements.txt ]; then pip install -r requirements.txt; fi

# Tools the paper's pipeline uses inside generated environments
RUN pip install pytest pipdeptree

CMD ["bash"]
