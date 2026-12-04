#!/usr/bin/env bash
# CodeHair wrapper: runs from any working directory (relative package paths keep working), stdlib Python 3.10+ only.
set -euo pipefail
here="$(cd "$(dirname "$0")" && { pwd -W 2>/dev/null || pwd; })"
PYTHONPATH="$here${PYTHONPATH:+;$PYTHONPATH}" exec python -B -m codehair "$@"
