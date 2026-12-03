FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update && \
    apt-get install -y --no-install-recommends git build-essential ca-certificates && \
    rm -rf /var/lib/apt/lists/*

RUN git clone --depth 1 https://github.com/OpenAutoCoder/Agentless.git /opt/Agentless

WORKDIR /opt/Agentless

RUN pip install --upgrade pip && \
    pip install -r requirements.txt

ENV PYTHONPATH=/opt/Agentless

# Running the pipeline needs an LLM key at run time, e.g.:
#   docker run -e OPENAI_API_KEY=... <image> ...
CMD ["bash"]
