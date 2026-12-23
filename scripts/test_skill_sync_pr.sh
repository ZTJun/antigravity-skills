#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORKFLOW="$ROOT/.github/workflows/sync-skills.yml"
SYNC="$ROOT/scripts/sync_skills.sh"

grep -q 'pull-requests: write' "$WORKFLOW"
grep -q 'peter-evans/create-pull-request@' "$WORKFLOW"
grep -q 'continue-on-error: true' "$WORKFLOW"
grep -q 'SYNC_SUMMARY_FILE: ${{ runner.temp }}/sync-summary.md' "$WORKFLOW"
! grep -q 'git push origin main' "$WORKFLOW"
grep -q 'SYNC_SUMMARY_FILE' "$SYNC"
grep -q 'failed_sources' "$SYNC"
grep -q 'uv run --no-project python' "$SYNC"
test -f "$ROOT/LICENSE-MIT"
grep -q 'MITNC-1.0' "$ROOT/LICENSE"
grep -q 'SEE LICENSE IN LICENSE' "$ROOT/package.json"

echo "skill sync PR checks passed"
