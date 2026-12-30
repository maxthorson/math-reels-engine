#!/bin/sh
set -eu
reels_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
export PYTHONPATH="$reels_dir/src${PYTHONPATH:+:$PYTHONPATH}"
exec "$reels_dir/.venv/bin/python" -m math_reels.cli "$@"
