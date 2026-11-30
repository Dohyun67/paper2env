#!/bin/sh
# Run paper2env on sample papers, then print a summary.
#
#   sh run_samples.sh                                       every paper in papers/
#   sh run_samples.sh papers/e9patch.pdf papers/pycg.pdf    only the papers given
#
# Results go to runs/<paper name>/. Needs Docker, and ANTHROPIC_API_KEY or Claude Code.
ROOT=$(cd "$(dirname "$0")" && pwd) || exit 1

[ -n "$ANTHROPIC_API_KEY" ] || command -v claude >/dev/null || {
    echo "error: set ANTHROPIC_API_KEY, or install Claude Code and log in" >&2; exit 1; }
docker info >/dev/null 2>&1 || { echo "error: Docker is not reachable" >&2; exit 1; }
[ -x "$ROOT/.venv/bin/paper2env" ] || sh "$ROOT/install.sh" || exit 1

# No papers given: use all of papers/.
[ $# -gt 0 ] || set -- "$ROOT"/papers/*.pdf

mkdir -p "$ROOT/runs"
for pdf in "$@"; do
    name=$(basename "$pdf" .pdf)
    echo "== $name"
    "$ROOT/.venv/bin/paper2env" run "$pdf" --out "$ROOT/runs/$name" | tee "$ROOT/runs/$name.txt"
done

echo "== summary"
for pdf in "$@"; do
    name=$(basename "$pdf" .pdf)
    result=$(grep -v '^report:' "$ROOT/runs/$name.txt" | tr '\n' ' ')
    printf '%-14s %s\n' "$name" "${result:-no result (the run crashed)}"
done
