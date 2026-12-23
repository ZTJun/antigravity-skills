#!/usr/bin/env bash
set -eu
exec uv run --no-project python -B "$(dirname "$0")/sync_skills.py" "$@"
