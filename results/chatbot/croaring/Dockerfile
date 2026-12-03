FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential cmake git ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# CRoaring, the C library presented in the paper (pinned release tag)
RUN git clone --depth 1 --branch v3.0.1 https://github.com/RoaringBitmap/CRoaring.git /CRoaring

WORKDIR /CRoaring
RUN cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON \
      -DENABLE_ROARING_TESTS=OFF \
    && cmake --build build -j"$(nproc)" \
    && cmake --install build \
    && ldconfig

# Tiny test program: bitmap of 0..999, and a membership check
RUN printf '%s\n' \
  '#include <stdio.h>' \
  '#include <roaring/roaring.h>' \
  'int main(void) {' \
  '  roaring_bitmap_t *r = roaring_bitmap_from_range(0, 1000, 1);' \
  '  printf("cardinality=%llu contains500=%d contains1000=%d\n",' \
  '         (unsigned long long)roaring_bitmap_get_cardinality(r),' \
  '         (int)roaring_bitmap_contains(r, 500), (int)roaring_bitmap_contains(r, 1000));' \
  '  roaring_bitmap_free(r);' \
  '  return 0;' \
  '}' > /smoke.c

WORKDIR /
CMD ["/bin/bash"]
