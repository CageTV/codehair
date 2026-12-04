#!/usr/bin/env bash
# CodeHair wrapper: runs from any working directory, stdlib Python 3.10+ only.
set -euo pipefail
cd "$(dirname "$0")"
exec python -m codehair "$@"
