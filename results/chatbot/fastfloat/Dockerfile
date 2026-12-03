FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends g++ cmake git ca-certificates make && rm -rf /var/lib/apt/lists/*

# fast_float: the header-only C++ library presented in the paper
RUN git clone --depth 1 --branch v6.1.6 https://github.com/fastfloat/fast_float.git /opt/fast_float \
 && cp -r /opt/fast_float/include/fast_float /usr/local/include/

# Small demo program using the library
RUN printf '%s\n' \
 '#include "fast_float/fast_float.h"' \
 '#include <cstdio>' \
 '#include <cstring>' \
 '#include <system_error>' \
 'int main() {' \
 '  const char *s = "0.2";' \
 '  double x;' \
 '  auto r = fast_float::from_chars(s, s + strlen(s), x);' \
 '  if (r.ec != std::errc()) { std::puts("parse failed"); return 1; }' \
 '  std::printf("%.17g\n", x);' \
 '  return 0;' \
 '}' > /opt/test.cpp

WORKDIR /opt
CMD ["/bin/bash"]
