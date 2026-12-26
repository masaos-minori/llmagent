#!/bin/bash
# build_llmctl_binary.sh
# デプロイ時に実行する Python モジュール (スキーマゲート・workflow 検証・Audit Writer・
# Event Bus の DB ツール・取込パイプライン等) を 1 本の Nuitka `--onefile` バイナリ
# `llmctl` にまとめて ${BIN_DIR} へ配置する。本番は /opt/llm/scripts (Python ソース) を
# 持たずに、deploy/start_agent.sh / init_db.sh / setup_services.sh からこのバイナリを呼ぶ。
#
#   llmctl <module> [args...]     例: llmctl agent.workflow.validate default.json
#   llmctl --list                 実行できる module の一覧
#   llmctl --check-imports        一覧の全 module を import だけして終了する (ビルド後の確認用)
#
# build_binaries.sh とは独立したスクリプトである。agent と MCP サーバーの rebuild unit
# (tools/manage_binaries.py の BINARY_SOURCES) には含めない。配置は本スクリプトが
# 1 ファイルの原子的な置き換えで行い、直前の版を ${BIN_DIR}/llmctl.prev に残す。
# 開発時は deploy/dev_ctl.sh (LLMCTL_BIN=deploy/dev_ctl.sh) が同じ module をソースから実行する。
#
# 実行前提 (build host のみ): build_binaries.sh と同じ
#   * Python 3.14 (dev headers: Python.h あり)
#   * patchelf >= 0.19
#   * nuitka (uv run --group build nuitka)
#
# 使用例:
#   cd /path/to/repo
#   bash deploy/build_llmctl_binary.sh
#   # 出力先を変更:
#   BIN_DIR=/opt/llm/bin OUTPUT_DIR=/data/nuitka_dist bash deploy/build_llmctl_binary.sh
#   # 直前の版へ戻す (Nuitka 不要):
#   bash deploy/build_llmctl_binary.sh --rollback

set -euo pipefail

BIN_DIR="${BIN_DIR:-/opt/llm/bin}"
OUTPUT_DIR="${OUTPUT_DIR:-/opt/llm/dist}"
BIN_NAME="llmctl"

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${REPO_ROOT}/scripts${PYTHONPATH:+:${PYTHONPATH}}"

# 直前の版へ戻す。Nuitka や uv の事前チェックより前に処理する。
if [[ "${1:-}" == "--rollback" ]]; then
    if [[ ! -f "${BIN_DIR}/${BIN_NAME}.prev" ]]; then
        echo "[FATAL] no previous binary: ${BIN_DIR}/${BIN_NAME}.prev" >&2
        exit 1
    fi
    mv -f "${BIN_DIR}/${BIN_NAME}.prev" "${BIN_DIR}/${BIN_NAME}"
    # build info はバイナリと一緒に戻す。前の版に無ければ現行分を消す (鮮度確認は unknown になる)。
    if [[ -f "${BIN_DIR}/${BIN_NAME}.prev.build-info.json" ]]; then
        mv -f "${BIN_DIR}/${BIN_NAME}.prev.build-info.json" "${BIN_DIR}/${BIN_NAME}.build-info.json"
    else
        rm -f "${BIN_DIR}/${BIN_NAME}.build-info.json"
    fi
    echo "rolled back: ${BIN_DIR}/${BIN_NAME}"
    exit 0
fi

# build_binaries.sh と同じ既定 (uv は既定でシステムの証明書ストアを使う / dev 依存を入れない)。
export UV_NO_DEV="${UV_NO_DEV:-1}"
export UV_SYSTEM_CERTS="${UV_SYSTEM_CERTS:-true}"

_cpu_threads="$(nproc 2>/dev/null || echo 2)"
NUTKA_JOBS="${NUTKA_JOBS:-$(( _cpu_threads / 2 > 0 ? _cpu_threads / 2 : 1 ))}"
NUTKA_EXTRA_FLAGS="${NUTKA_EXTRA_FLAGS:-}"

# ── 事前チェック ──────────────────────────────────────────────────────────────
command -v uv >/dev/null 2>&1 || { echo "[FATAL] uv not found. Install uv first." >&2; exit 1; }

if ! command -v patchelf >/dev/null 2>&1; then
    echo "[FATAL] patchelf not found; nuitka --onefile requires patchelf >= 0.19." >&2
    exit 1
fi
_pe_ver="$(patchelf --version 2>/dev/null | awk '{print $2}')"
_pe_major="${_pe_ver%%.*}"
_pe_minor="${_pe_ver#*.}"; _pe_minor="${_pe_minor%%.*}"
[[ "${_pe_major}" =~ ^[0-9]+$ ]] || _pe_major=0
[[ "${_pe_minor}" =~ ^[0-9]+$ ]] || _pe_minor=0
if (( _pe_major * 100 + _pe_minor < 19 )); then
    echo "[FATAL] patchelf ${_pe_ver} is too old; nuitka 4.x rejects patchelf < 0.19." >&2
    exit 1
fi

# ビルド専用 venv を runtime 依存と build グループだけに揃える (exact sync)。
# `uv run` は余分なパッケージを消さないため、開発用 .venv をそのまま使うと mypy / pygments /
# opentelemetry などの開発依存まで Nuitka が辿って binary に同梱する (agent の実測で対象
# module が 2003 -> 1316 本、拡張 module が 94 -> 13 本に減る)。BUILD_VENV で場所を変えられる。
export UV_PROJECT_ENVIRONMENT="${UV_PROJECT_ENVIRONMENT:-${BUILD_VENV:-${XDG_CACHE_HOME:-${HOME}/.cache}/llmagent-build-venv}}"
if ! uv sync --frozen --no-dev --group build >/dev/null; then
    echo "[FATAL] could not prepare the build venv ${UV_PROJECT_ENVIRONMENT} (uv sync --frozen --no-dev --group build)." >&2
    exit 1
fi

NUTKA_VERSION="${NUTKA_VERSION:-4.2.2}"
if uv run --group build nuitka --version >/dev/null 2>&1; then
    NUTKA_CMD=( uv run --group build nuitka )
elif uv run --with "nuitka[onefile]==${NUTKA_VERSION}" nuitka --version >/dev/null 2>&1; then
    NUTKA_CMD=( uv run --with "nuitka[onefile]==${NUTKA_VERSION}" nuitka )
else
    echo "[FATAL] nuitka not available." >&2
    exit 1
fi

mkdir -p "${OUTPUT_DIR}" "${BIN_DIR}"
FS_TYPE="$(df -T "${OUTPUT_DIR}" 2>/dev/null | awk 'NR==2 {print $2}')"
if [[ "${FS_TYPE}" == *"tmpfs"* && "${ALLOW_TMPFS_OUTPUT:-0}" != "1" ]]; then
    echo "[FATAL] OUTPUT_DIR ${OUTPUT_DIR} is on tmpfs (${FS_TYPE}); set ALLOW_TMPFS_OUTPUT=1 to override." >&2
    exit 1
fi

# ── ランチャ生成 ──────────────────────────────────────────────────────────────
# ランチャは module 名から各 module の main を呼ぶ。`python -m <module>` の `__main__`
# ブロックと同じ順序 (ConfigLoader.restrict_to → main) を再現する。runpy は使わない
# (Nuitka のコンパイル済み module では動作が保証されないため)。import は関数内で行い、
# 呼ばれた module だけを読み込む。Nuitka は関数内 import も静的に辿って同梱する。
# ランチャ名は scripts/ の既存パッケージ・モジュールと衝突させない。
LAUNCHER_DIR="${OUTPUT_DIR}/.launchers_llmctl"
STAGE_DIR="${OUTPUT_DIR}/stage_llmctl"
rm -rf "${LAUNCHER_DIR}" "${STAGE_DIR}"
mkdir -p "${LAUNCHER_DIR}" "${STAGE_DIR}"
trap 'rm -rf "${LAUNCHER_DIR}"' EXIT
LAUNCHER="${LAUNCHER_DIR}/${BIN_NAME}_launcher.py"
cat > "${LAUNCHER}" <<'LAUNCHER_PY'
# Auto-generated by build_llmctl_binary.sh (nuitka4.x launcher)
import sys


def _restrict(config_file):
    from shared.config_loader import ConfigLoader

    ConfigLoader.restrict_to(config_file)


def _validate():
    from agent.workflow.validate import main

    return main()


def _audit_writer():
    from audit_store.writer_main import main

    _restrict("audit_writer.toml")
    return main()


def _create_schema():
    from db.create_schema import cli_main

    return cli_main()


def _recovery_drill():
    from db.recovery_drill import cli_main

    return cli_main()


def _schema_gate():
    from db.schema_gate import main

    _restrict("agent.toml")
    return main()


def _archive_dir():
    from db.archive_dir import main

    _restrict("agent.toml")
    return main()


def _db_tools():
    from eventbus.db_tools import main

    return main()


def _token_preflight():
    from eventbus.token_preflight import main

    return main()


def _health_predicate():
    from eventbus.health_predicate import main

    return main()


def _toml_get():
    from shared.toml_get import main

    return main()


def _dedup_init():
    from shared.mcp_dedup_init import main

    return main()


def _crawler():
    from rag.ingestion.crawler import main

    _restrict("crawler.toml")
    return main()


def _chunk_splitter():
    from rag.ingestion.chunk_splitter import main

    _restrict("chunk_splitter.toml")
    return main()


def _ingester():
    from rag.ingestion.ingester import main

    _restrict("ingester.toml")
    return main()


COMMANDS = {
    "agent.workflow.validate": _validate,
    "audit_store.writer_main": _audit_writer,
    "db.archive_dir": _archive_dir,
    "db.create_schema": _create_schema,
    "db.recovery_drill": _recovery_drill,
    "db.schema_gate": _schema_gate,
    "eventbus.db_tools": _db_tools,
    "eventbus.health_predicate": _health_predicate,
    "eventbus.token_preflight": _token_preflight,
    "rag.ingestion.chunk_splitter": _chunk_splitter,
    "rag.ingestion.crawler": _crawler,
    "rag.ingestion.ingester": _ingester,
    "shared.mcp_dedup_init": _dedup_init,
    "shared.toml_get": _toml_get,
}

_IMPORTS = (
    "agent.workflow.validate",
    "audit_store.writer_main",
    "db.archive_dir",
    "db.create_schema",
    "db.recovery_drill",
    "db.schema_gate",
    "eventbus.db_tools",
    "eventbus.health_predicate",
    "eventbus.token_preflight",
    "rag.ingestion.chunk_splitter",
    "rag.ingestion.crawler",
    "rag.ingestion.ingester",
    "shared.mcp_dedup_init",
    "shared.toml_get",
)


def _check_imports():
    import importlib

    for name in _IMPORTS:
        importlib.import_module(name)
    sys.stdout.write("llmctl: %d modules import cleanly\n" % len(_IMPORTS))
    return 0


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help", "--list"):
        sys.stdout.write("usage: llmctl <module> [args...]\n")
        for name in sorted(COMMANDS):
            sys.stdout.write("  %s\n" % name)
        return 0 if len(sys.argv) >= 2 else 2
    if sys.argv[1] == "--check-imports":
        return _check_imports()
    handler = COMMANDS.get(sys.argv[1])
    if handler is None:
        sys.stderr.write("llmctl: unknown module %r (see --list)\n" % sys.argv[1])
        return 2
    sys.argv = sys.argv[1:]
    code = handler()
    return 0 if code is None else code


if __name__ == "__main__":
    sys.exit(main())
LAUNCHER_PY

NUTKA_ARGS=(
    --onefile
    --lto=no
    --python-flag=no_docstrings
    --noinclude-unittest-mode=nofollow
    --noinclude-pytest-mode=nofollow
    --noinclude-setuptools-mode=nofollow
    --noinclude-pydoc-mode=nofollow
    --noinclude-IPython-mode=nofollow
    --nofollow-import-to=tkinter
    --nofollow-import-to=doctest
    # sudachipy のリソースは rag.ingestion が使う (agent binary と同じ同梱が必要)。
    --include-package-data=sudachipy
    # eventbus.db_conn / db_tools はモジュールの隣の schema.sql を読む (.py 以外は自動では同梱されない)。
    --include-data-files="${REPO_ROOT}/scripts/eventbus/schema.sql=eventbus/schema.sql"
    --remove-output
    --jobs="${NUTKA_JOBS}"
)
if [[ -n "${NUTKA_EXTRA_FLAGS}" ]]; then
    # 意図的に単語分割してフラグを渡す
    # shellcheck disable=SC2206
    NUTKA_ARGS+=(${NUTKA_EXTRA_FLAGS})
fi
NUTKA_ARGS+=(--output-dir="${OUTPUT_DIR}" "${LAUNCHER}")

echo "=== build_llmctl_binary.sh: Nuitka --onefile ビルド開始 ==="
echo "  BIN_DIR    : ${BIN_DIR}"
echo "  OUTPUT_DIR : ${OUTPUT_DIR} (${FS_TYPE:-unknown})"
echo "  NUTKA_CMD  : ${NUTKA_CMD[*]}"
start=${SECONDS}
if ! "${NUTKA_CMD[@]}" "${NUTKA_ARGS[@]}"; then
    echo "[FATAL] Nuitka build failed for ${BIN_NAME}; ${BIN_DIR} was not touched." >&2
    exit 1
fi
elapsed=$(( SECONDS - start ))

produced=""
for cand in "${OUTPUT_DIR}/${BIN_NAME}_launcher.bin" "${OUTPUT_DIR}/${BIN_NAME}_launcher"; do
    if [[ -f "${cand}" ]]; then produced="${cand}"; break; fi
done
if [[ -z "${produced}" ]]; then
    echo "[FATAL] Expected Nuitka output not found in ${OUTPUT_DIR}." >&2
    exit 1
fi
mv -f "${produced}" "${STAGE_DIR}/${BIN_NAME}"
chmod 0755 "${STAGE_DIR}/${BIN_NAME}"

# スモークテスト: 入れ替え前に ELF であり、全 module が import できることを確認する。
if [[ "$(head -c 4 "${STAGE_DIR}/${BIN_NAME}" | od -An -c | tr -d ' ')" != '177ELF' ]]; then
    echo "[FATAL] ${STAGE_DIR}/${BIN_NAME} is not an ELF binary; ${BIN_DIR} was not touched." >&2
    exit 1
fi
smoke_out="$(LLMAGENT_CONFIG_DIR="${REPO_ROOT}/config" timeout 120 "${STAGE_DIR}/${BIN_NAME}" --check-imports 2>&1 < /dev/null || true)"
if ! grep -q 'import cleanly' <<< "${smoke_out}"; then
    echo "[FATAL] smoke test failed: ${BIN_NAME} cannot import all modules; ${BIN_DIR} was not touched." >&2
    tail -n 12 <<< "${smoke_out}" >&2
    exit 1
fi
echo "  smoke: ${smoke_out}"

# スモークテスト: 同梱した schema.sql で Event Bus の DB を作れることを確認する。
schema_dir="$(mktemp -d)"
printf 'db_path = "%s/eventbus.sqlite"\n' "${schema_dir}" > "${schema_dir}/eventbus.toml"
if ! schema_out="$(cd "${schema_dir}" && EVENTBUS_CONFIG_PATH="${schema_dir}/eventbus.toml" LLMAGENT_CONFIG_DIR="${REPO_ROOT}/config" \
    timeout 120 "${STAGE_DIR}/${BIN_NAME}" eventbus.db_tools ensure 2>&1 < /dev/null)"; then
    rm -rf "${schema_dir}"
    echo "[FATAL] smoke test failed: ${BIN_NAME} cannot create the Event Bus schema; ${BIN_DIR} was not touched." >&2
    tail -n 8 <<< "${schema_out}" >&2
    exit 1
fi
rm -rf "${schema_dir}"

# 配置: 同一ディレクトリ内の rename で原子的に入れ替え、直前の版を .prev に残す。
chmod 0755 "${BIN_DIR}"
cp -f "${STAGE_DIR}/${BIN_NAME}" "${BIN_DIR}/${BIN_NAME}.new"
chmod 0755 "${BIN_DIR}/${BIN_NAME}.new"
if [[ -f "${BIN_DIR}/${BIN_NAME}" ]]; then
    cp -f "${BIN_DIR}/${BIN_NAME}" "${BIN_DIR}/${BIN_NAME}.prev"
    rm -f "${BIN_DIR}/${BIN_NAME}.prev.build-info.json"
    if [[ -f "${BIN_DIR}/${BIN_NAME}.build-info.json" ]]; then
        cp -f "${BIN_DIR}/${BIN_NAME}.build-info.json" "${BIN_DIR}/${BIN_NAME}.prev.build-info.json"
    fi
fi
mv -f "${BIN_DIR}/${BIN_NAME}.new" "${BIN_DIR}/${BIN_NAME}"
python3 "${REPO_ROOT}/tools/manage_binaries.py" write-info \
    --binary "${BIN_DIR}/${BIN_NAME}" --module "llmctl" --repo "${REPO_ROOT}"
rm -rf "${STAGE_DIR}"

size_h="$(du -h "${BIN_DIR}/${BIN_NAME}" | cut -f1)"
echo ""
echo "=== build_llmctl_binary.sh: 完了 ==="
echo "  ${BIN_DIR}/${BIN_NAME}  build=${elapsed}s size=${size_h}"
echo "  sha256: $(sha256sum "${BIN_DIR}/${BIN_NAME}" | awk '{print $1}')"
echo "  source commit: $(git -C "${REPO_ROOT}" rev-parse --short HEAD 2>/dev/null || echo unknown)"
echo "戻すには: bash deploy/build_llmctl_binary.sh --rollback"
