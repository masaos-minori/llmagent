#!/bin/bash
# dev_ctl.sh
# Development stand-in for the llmctl binary: runs a Python module from the source tree.
#
#   LLMCTL_BIN=deploy/dev_ctl.sh bash deploy/init_db.sh
#
# Production never uses this file; it runs /opt/llm/bin/llmctl and needs no source tree.
# Usage: dev_ctl.sh <module> [args...]   (same call shape as the llmctl binary)
# DEPLOY_SCRIPTS overrides the source directory (the deploy tests point it at a sandbox).

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${DEPLOY_SCRIPTS:-${REPO_ROOT}/scripts}"
export UV_SYSTEM_CERTS="${UV_SYSTEM_CERTS:-true}"
exec uv run --directory "${DEPLOY_ROOT:-${REPO_ROOT}}" --frozen --no-dev python -m "$@"
