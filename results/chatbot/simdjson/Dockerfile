FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential cmake git ca-certificates \
 && rm -rf /var/lib/apt/lists/*

# simdjson (the parser presented in the paper); a tagged release of the open-source library
RUN git clone --depth 1 --branch v3.10.1 https://github.com/simdjson/simdjson.git /opt/simdjson

RUN cd /opt/simdjson \
 && cmake -B build -DCMAKE_BUILD_TYPE=Release \
 && cmake --build build -j"$(nproc)" \
 && cmake --install build \
 && ldconfig

# small test program that parses a JSON document and reports the SIMD implementation in use
WORKDIR /work
RUN printf '%s\n' \
  '#include "simdjson.h"' \
  '#include <iostream>' \
  'int main() {' \
  '  simdjson::ondemand::parser parser;' \
  '  simdjson::padded_string json(std::string_view(R"({"Width":800,"Height":600,"array":[116,943,234]})"));' \
  '  auto doc = parser.iterate(json);' \
  '  int64_t w = doc["Width"];' \
  '  std::cout << w << " " << simdjson::get_active_implementation()->name() << std::endl;' \
  '  return 0;' \
  '}' > check.cpp \
 && g++ -std=c++17 -O2 check.cpp -o /usr/local/bin/check -lsimdjson

CMD ["/bin/bash"]
