#!/bin/bash
# build_launcher_stub.sh
# deploy/launcher_stub.c をコンパイルし、staging ディレクトリの llmagent-stub に置く。
# /opt/llm へは配置しない (配置とプログラム名のハードリンクは module set の入れ替え側)。
#
# 使用例:
#   bash deploy/build_launcher_stub.sh
#   MODULES_STAGE_DIR=/data/stage CC=gcc bash deploy/build_launcher_stub.sh

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STAGE_DIR="$(realpath -m "${MODULES_STAGE_DIR:-${XDG_CACHE_HOME:-${HOME}/.cache}/llmagent-modules/stage}")"
case "${STAGE_DIR}/" in
    /opt/llm/*)
        echo "[FATAL] the staging directory must not be under /opt/llm: ${STAGE_DIR}" >&2
        exit 1
        ;;
esac
mkdir -p "${STAGE_DIR}"

tmp="$(mktemp "${STAGE_DIR}/.llmagent-stub.XXXXXX")"
trap 'rm -f "${tmp}"' EXIT
"${CC:-cc}" -O2 -Wall -Wextra -Werror -o "${tmp}" "${REPO_ROOT}/deploy/launcher_stub.c"
chmod 0755 "${tmp}"
mv -f "${tmp}" "${STAGE_DIR}/llmagent-stub"
python3 "${REPO_ROOT}/tools/manage_binaries.py" write-info \
    --binary "${STAGE_DIR}/llmagent-stub" --module launcher_stub --repo "${REPO_ROOT}" >/dev/null
echo "[INFO] built ${STAGE_DIR}/llmagent-stub"
