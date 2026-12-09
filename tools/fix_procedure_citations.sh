#!/usr/bin/env bash
# tools/fix_procedure_citations.sh — run the citation fixer over the plan's procedure documents.
# Usage: bash tools/fix_procedure_citations.sh [--apply]
set -uo pipefail
cd "$(dirname "$0")/.."
APPLY="${1:-}"
dirty=0
for f in implementations/20261207-161213_*.md; do
  if uv run python tools/fix_procedure_line_citations.py "$f" $APPLY >/tmp/opencode/fix.out; then
    continue
  fi
  dirty=$((dirty + 1))
  echo "== $(basename "$f")"
  sed 's/^/  /' /tmp/opencode/fix.out
  if [ -n "$APPLY" ]; then
    echo "  recheck:"
    uv run python tools/check_procedure_line_citations.py "$f" --quiet | sed 's/^/    /'
  fi
done
echo "documents with corrections or stale claims: $dirty"
