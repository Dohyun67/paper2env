#!/bin/sh
# Install paper2env into a virtual environment (.venv).
set -e                           # stop at the first error
cd "$(dirname "$0")"

python3 -m venv .venv            # create the virtual environment
. .venv/bin/activate             # switch to it

# Install paper2env together with its dependencies (pypdf, anthropic).
# pip reads the dependency list from pyproject.toml.
pip install -e .

echo
echo "Done. To use paper2env, run:  . .venv/bin/activate"
