#!/bin/bash
# build_binaries.sh
# エージェント本体と各 MCP サーバー（計11 名）を Nuitka `--onefile` でビルドして
# ${BIN_DIR} へ配置する。エージェントは単独ビルド、10 本の MCP サーバーは 1 回の
# Nuitka 起動 (multi-main) で 1 つのバイナリにまとめ、インストール名のハードリンク
# (失敗時はコピー) で 10 名分に配置する。sudachipy のリソースを同梱し、config/・
# Sudachi 辞書・sqlite-vec(vec0.so) は外部配置のままにする。
#
# 実行前提 (build host のみ。/opt/llm へデプロイされない):
#   * Python 3.14 (dev headers: Python.h あり)
#   * patchelf
#   * nuitka (uv run --group build nuitka で利用可能。[dependency-groups] build)
#
# 使用例:
#   cd /path/to/repo
#   bash deploy/build_binaries.sh
#   # LTO を有効化 (既定は無効。ビルド時間・メモリが増える):
#   NUTKA_LTO=yes bash deploy/build_binaries.sh
#   # デバッグ用 (strip しない。サイズは増える):
#   NUTKA_UNSTRIPPED=1 bash deploy/build_binaries.sh
#   # 出力先を変更:
#   BIN_DIR=/opt/llm/bin OUTPUT_DIR=/data/nuitka_dist bash deploy/build_binaries.sh
#   # 一部のバイナリのみ再ビルド (空白区切りの出力名。選ばれた MCP は 1 起動にまとまる):
#   BUILD_ONLY="agent" bash deploy/build_binaries.sh
#   # 直前の swap 前のバイナリ一式へ戻す (Nuitka 不要。${BIN_DIR}.prev から復元):
#   bash deploy/build_binaries.sh --rollback
#   # 同時にビルドするバイナリ数 (既定 2。1 で直列)。1 本あたりの --jobs は自動で調整される:
#   NUTKA_PARALLEL=4 bash deploy/build_binaries.sh
#   # ccache 用の __helpers.h 共通化 (既定 有効) を無効化:
#   NUTKA_HELPERS_CANON=0 bash deploy/build_binaries.sh
#
# ビルドは ${OUTPUT_DIR}/stage に出力し、要求した全バイナリが成功した後にだけ
# tools/manage_binaries.py swap で ${BIN_DIR} へ入れ替える。各バイナリの横に
# <name>.build-info.json (ビルド元 commit・checksum) を記録し、入れ替え前の一式は
# ${BIN_DIR}.prev に残す。
#
# nuitka4.x に関する注記:
#   --onefile（スタンドアロン実行可能）と --module（インポート用拡張モジュール）は
#   x4 で両立できない。そのため各エントリの __main__ を再現するランチャ (.py) を
#   生成し、それを --onefile の対象としてコンパイルする。位置 main は 1 本しか渡せ
#   ないため、multi-main は --main=PATH の繰り返しで渡す (4.2.2 で実行確認)。
#   multi-main の onefile は起動時のファイル名から main を選ぶ (name dispatch)。
#   名前がどれとも一致しない起動は Nuitka が FATAL で拒否する。そのため MCP の
#   ランチャ名はインストール名 (mcp_<server>) と一致していなければならない。

set -euo pipefail

# ── 設定 (環境変数で上書き可能) ───────────────────────────────────────────────
BIN_DIR="${BIN_DIR:-/opt/llm/bin}"
OUTPUT_DIR="${OUTPUT_DIR:-/opt/llm/dist}"

# プロジェクトの `agent` / `mcp_servers` は installed package ではない
# (scripts/ に __init__.py が無い)。tests/conftest.py が sys.path に挿入するのと同様、
# nuitka が対象モジュールを解析できるように PYTHONPATH に scripts/ を追加する。
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${REPO_ROOT}/scripts${PYTHONPATH:+:${PYTHONPATH}}"

# 直前のバイナリ一式へ戻す。Nuitka や uv の事前チェックより前に処理する。
if [[ "${1:-}" == "--rollback" ]]; then
    exec python3 "${REPO_ROOT}/tools/manage_binaries.py" rollback --bin-dir "${BIN_DIR}"
fi

# 既定の Nuitka フラグ (サイズ最小化重視)。
#   --onefile            : 単一バイナリ (payload は既定で圧縮される。--onefile-no-compression は使わない)
#   --include-package-data=sudachipy : sudachipy/resources/* の同梱 (必須・数KB)
#   --lto                : 既定 no (NUTKA_LTO=yes で有効化)。計測 (agent, 非圧縮同条件) で
#                          サイズ差は約 0.5% に留まり時間短縮も確認できなかったため。
#   --python-flag=no_docstrings : docstring を除去。実行時の __doc__ 依存は scripts/ の
#                          ビルド対象経路に無い (argparse description の 2 箇所は非ビルド対象)。
#                          -O (no_asserts) は assert の実行時ガード用途を壊しうるため使わない。
#   --noinclude-*-mode=nofollow : 取り込むと巨大化する開発用パッケージの追跡を抑止
#   --nofollow-import-to : テスト/GUI 等、実行に不要なモジュールの追跡を抑止
#   --remove-output      : ビルド中間物 (*.build, *.onefile-build) を削除しディスクを節約
# strip は nuitka の既定 (有効) に任せる。--unstripped はトレース用に NUTKA_UNSTRIPPED=1 で有効化。
BASE_NUTKA_ARGS=(
    --onefile
    --include-package-data=sudachipy
    --lto="${NUTKA_LTO:-no}"
    --python-flag=no_docstrings
    --noinclude-unittest-mode=nofollow
    --noinclude-pytest-mode=nofollow
    --noinclude-setuptools-mode=nofollow
    --noinclude-pydoc-mode=nofollow
    --noinclude-IPython-mode=nofollow
    --noinclude-dask-mode=nofollow
    --noinclude-numba-mode=nofollow
    --nofollow-import-to=tkinter
    --nofollow-import-to=doctest
    # テストコードの追跡抑止。`*.tests` のような包括パターンは、実行に必須の
    # jinja2.tests (jinja2.defaults が import する) まで除外して起動不能にするため、
    # パッケージ名を明示する。ここに無いパッケージの tests は追跡されるだけで (サイズ増)、
    # 起動不能にはならない。
    --nofollow-import-to=colorama.tests
    --nofollow-import-to=gitdb.test
    --nofollow-import-to=jsonschema.tests
    --nofollow-import-to=jsonschema_specifications.tests
    --nofollow-import-to=networkx.tests
    --nofollow-import-to=referencing.tests
    --nofollow-import-to=regex.tests
    --nofollow-import-to=smmap.test
    --nofollow-import-to=stevedore.tests
    --nofollow-import-to=tld.tests
    --nofollow-import-to=tornado.test
    --nofollow-import-to=traitlets.tests
    --nofollow-import-to=werkzeug.test
    --remove-output
)
if [[ "${NUTKA_UNSTRIPPED:-0}" == "1" ]]; then
    BASE_NUTKA_ARGS+=(--unstripped)
fi

# 並列ビルド設定。1 で agent → MCP グループの直列。2 以上で agent ビルドと MCP
# グループ (multi-main 1 起動) を重ねる (同時に走る Nuitka 起動は最大 2)。
# ccache が温まると 1 起動のビルドは Nuitka の Python 側処理 (単一スレッド) が支配的
# になり、並列化が効く。4 スレッド/RAM 7GB の実測では、2 並列で壁時間 1.6 倍速、
# 4 並列で 2.0 倍速 (RAM の下限は約 2GB)。
NUTKA_PARALLEL="${NUTKA_PARALLEL:-2}"
if [[ ! "${NUTKA_PARALLEL}" =~ ^[1-9][0-9]*$ ]]; then
    echo "[FATAL] NUTKA_PARALLEL must be a positive integer (got '${NUTKA_PARALLEL}')." >&2
    exit 1
fi

# C コンパイラの同時実行数 (--jobs、1 バイナリあたり)。既定は CPU スレッド数を
# max(NUTKA_PARALLEL, 2) で割った値 (最小 1)。直列と 2 並列は従来の「半分」と同じで、
# 全 CPU を使うと LTO リンク時にメモリ不足になりやすいため。NUTKA_JOBS で上書き可能。
_cpu_threads="$(nproc 2>/dev/null || echo 2)"
_jobs_divisor=$(( NUTKA_PARALLEL > 2 ? NUTKA_PARALLEL : 2 ))
NUTKA_JOBS="${NUTKA_JOBS:-$(( _cpu_threads / _jobs_divisor > 0 ? _cpu_threads / _jobs_divisor : 1 ))}"
BASE_NUTKA_ARGS+=(--jobs="${NUTKA_JOBS}")

# ホスト固有のフラグ (空白区切り)。BASE の後に追加され、同一オプションは後勝ち。例: --lto=no (低メモリ用)。
NUTKA_EXTRA_FLAGS="${NUTKA_EXTRA_FLAGS:-}"

# 空白区切りの出力バイナリ名 (例: "agent mcp_shell") のみビルドする。空なら全件。
BUILD_ONLY="${BUILD_ONLY:-}"

# 遅延 import (--include-module)。PoC で発見した遅延 import を記載。
# rag_pipeline_server 現行には rag.pipeline の遅延 import は無し (未検証なら追加)。
# 例: LAZY_IMPORTS=("rag.pipeline")
LAZY_IMPORTS=()

# Nuitka コマンド (既定は `uv run --group build nuitka`)。
# nuitka は [dependency-groups] build に宣言済み。`uv sync` で導入されるため
# fresh 環境でも主経路が成立する。バージョンは pyproject の build グループと
# 合わせる (pyproject は shell 変数を展開できないため固定。NUTKA_VERSION 既定と一致)。
NUTKA_VERSION="${NUTKA_VERSION:-4.2.2}"
NUTKA_PRIMARY_CMD=( uv run --group build nuitka )
# [onefile] extra は zstandard を含む。無いと onefile payload が非圧縮になり約2倍のサイズになる。
NUTKA_FALLBACK_CMD=( uv run --with "nuitka[onefile]==${NUTKA_VERSION}" nuitka )
# 同じ環境で Nuitka を import できる Python (tools/generate_nuitka_helpers_header.py 用)。
NUTKA_PRIMARY_PY=( uv run --group build python )
NUTKA_FALLBACK_PY=( uv run --with "nuitka[onefile]==${NUTKA_VERSION}" python )
# dev 依存 (mypy 等) を build 環境に入れない。Nuitka が辿るファイルが約4割減り時間が半減する。
export UV_NO_DEV="${UV_NO_DEV:-1}"

# uv は既定で内蔵の証明書バンドルを使うため、システムの証明書ストアにしか証明書がない
# 環境では PyPI から nuitka を取得できず UnknownIssuer で失敗する。他の deploy スクリプト
# と同様に既定でシステムの証明書ストアを使う (UV_SYSTEM_CERTS=false で無効化できる)。
export UV_SYSTEM_CERTS="${UV_SYSTEM_CERTS:-true}"

# ── エントリ表 (モジュールパス : 出力バイナリ名 : サーバークラス : 設定ファイル名) ──
# 計11件 (エージェント1 + MCP サーバー10)。出力名は config/agent.toml の
# [mcp_servers.<key>] セクション名 に準拠 (例: mcp_servers.shell -> mcp_shell)。
# クラス名が空のエントリは agent.repl のように main() を呼ぶ種別 (設定ファイル名も空)。
# 設定ファイル名はサーバークラスの own_config_file と一致させる (ランチャが import 前に
# ConfigLoader.restrict_to() で隔離するために使う)。
# agent は単独ビルド (AGENT_ENTRY)、MCP は ENTRIES の選んだ分だけ 1 回の multi-main
# ビルドで 1 バイナリにまとめる。tests/mcp_servers/test_config_isolation_import.py が
# ENTRIES 配列からクラス付き行 (MCP) を読み取するため、MCP 行はこの配列に置く。
# 出力名 (agent 含む) は tests/tools/test_manage_binaries.py の名前抽出が
# 行頭引用符の 1 行エントリとして読むため、両配列とも 1 行 1 エントリ形式にする。
AGENT_ENTRY=(
    "agent.repl:agent::"
)
ENTRIES=(
    "mcp_servers.shell.shell_server:mcp_shell:ShellMCPServer:shell_mcp_server.toml"
    "mcp_servers.git.git_server:mcp_git:GitMCPServer:git_mcp_server.toml"
    "mcp_servers.web_search.web_search_server:mcp_web_search:WebSearchMCPServer:web_search_mcp_server.toml"
    "mcp_servers.file.delete_server:mcp_file_delete:FileDeleteMCPServer:file_delete_mcp_server.toml"
    "mcp_servers.file.write_server:mcp_file_write:FileWriteMCPServer:file_write_mcp_server.toml"
    "mcp_servers.file.read_server:mcp_file_read:FileReadMCPServer:file_read_mcp_server.toml"
    "mcp_servers.github.github_server:mcp_github:GithubMCPServer:github_mcp_server.toml"
    "mcp_servers.cicd.cicd_server:mcp_cicd:CiCdMCPServer:cicd_mcp_server.toml"
    "mcp_servers.rag_pipeline.rag_pipeline_server:mcp_rag_pipeline:RagPipelineMCPServer:rag_pipeline_mcp_server.toml"
    "mcp_servers.mdq.mdq_server:mcp_mdq:MdqMCPServer:mdq_mcp_server.toml"
)

# ── 事前チェック ──────────────────────────────────────────────────────────────
command -v uv >/dev/null 2>&1 || { echo "[FATAL] uv not found. Install uv first." >&2; exit 1; }

# Nuitka は Python.h (開発ヘッダ) を持つ Python を要求する。uv が選ぶ Python がシステムの
# python3.14 でヘッダ無し (libpython3.14-dev 未導入) の場合、nuitka は exit 1 で終了し、
# 後段で「nuitka not available」と誤認される。uv 管理の Python (ヘッダ同梱) へ切り替える。
# UV_PYTHON 明示時はそれを尊重する。切替時は .venv を再作成させないため
# UV_PROJECT_ENVIRONMENT もビルド専用 venv に向ける (明示済みならそれを尊重)。
_py_has_headers() {
    "$1" -c 'import os, sys, sysconfig; sys.exit(0 if os.path.exists(os.path.join(sysconfig.get_paths()["include"], "Python.h")) else 1)' 2>/dev/null
}
if [[ -z "${UV_PYTHON:-}" ]]; then
    _default_py="$(uv python find 2>/dev/null || true)"
    if [[ -n "${_default_py}" ]] && ! _py_has_headers "${_default_py}"; then
        for _cand in "$(uv python dir 2>/dev/null)"/cpython-3.1[3-9]*/bin/python3.*; do
            if [[ -x "${_cand}" ]] && _py_has_headers "${_cand}"; then
                export UV_PYTHON="${_cand}"
                export UV_PROJECT_ENVIRONMENT="${UV_PROJECT_ENVIRONMENT:-${XDG_CACHE_HOME:-${HOME}/.cache}/llmagent-build-venv}"
                echo "[INFO] ${_default_py} has no Python.h; using uv-managed ${UV_PYTHON} (venv: ${UV_PROJECT_ENVIRONMENT})." >&2
                break
            fi
        done
        if [[ -z "${UV_PYTHON:-}" ]]; then
            echo "[WARN] ${_default_py} has no Python.h and no uv-managed Python with headers was found." >&2
            echo "       Install libpython3.14-dev, or run 'uv python install 3.14'." >&2
        fi
    fi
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

# nuitka の実コマンドを解決する。既定 (NUTKA_PRIMARY_CMD) が解決できなければ
# `uv run --with nuitka` で都度解決する (フォールバック用。既定は build グループ)。
if "${NUTKA_PRIMARY_CMD[@]}" --version >/dev/null 2>&1; then
    NUTKA_CMD=( "${NUTKA_PRIMARY_CMD[@]}" )
    NUTKA_PY=( "${NUTKA_PRIMARY_PY[@]}" )
elif "${NUTKA_FALLBACK_CMD[@]}" --version >/dev/null 2>&1; then
    NUTKA_CMD=( "${NUTKA_FALLBACK_CMD[@]}" )
    NUTKA_PY=( "${NUTKA_FALLBACK_PY[@]}" )
else
    echo "[INFO] fallback nuitka output (cause of failure):" >&2
    "${NUTKA_FALLBACK_CMD[@]}" --version 2>&1 | head -5 >&2 || true
    echo "[FATAL] nuitka not available (tried: '${NUTKA_PRIMARY_CMD[*]}' and '${NUTKA_FALLBACK_CMD[*]}')." >&2
    exit 1
fi
# patchelf の事前チェック。nuitka 4.x は既知のバグ版 (0.18.x) をコンパイル時に拒否する
# (実行段階ではなく、C ビルド後に FATAL で止まる)。検出を早期化し明確なエラーにする。
if command -v patchelf >/dev/null 2>&1; then
    _pe_ver="$(patchelf --version 2>/dev/null | awk '{print $2}')"
    if [[ -n "${_pe_ver}" ]]; then
        _pe_major="${_pe_ver%%.*}"
        _pe_minor="${_pe_ver#*.}"; _pe_minor="${_pe_minor%%.*}"
        [[ "${_pe_major}" =~ ^[0-9]+$ ]] || _pe_major=0
        [[ "${_pe_minor}" =~ ^[0-9]+$ ]] || _pe_minor=0
        if (( _pe_major * 100 + _pe_minor < 19 )); then
            echo "[FATAL] patchelf ${_pe_ver} is too old; nuitka 4.x rejects patchelf < 0.19." >&2
            echo "       Upgrade patchelf to >= 0.19 (e.g. 'pip install --user patchelf'). or set PATH ahead of it." >&2
            exit 1
        fi
    else
        echo "[WARN] patchelf --version returned nothing; assuming compatible." >&2
    fi
else
    echo "[WARN] patchelf not found; nuitka --onefile が失敗する可能性がある。" >&2
fi
# ccache: nuitka の Scons は ccache を使う。CCACHE_DIR が読み取り専用だと
# "ccache: error: Permission denied" で C ビルドが中断する。
# ディレクトリ未作成は「書けない」ではない (初回は ccache が作る) ため、先に作成を試みる。
# 書けない場合は、無効化する前にユーザー用の既定ディレクトリへ切り替える。Gentoo の
# CCACHE_DIR=/var/tmp/ccache (root:portage) では無効化すると全 C ファイルが毎回再コンパイルされる。
# 切替先も書けない場合のみ無効化する。
_ccache_dir_writable() {
    mkdir -p "$1" 2>/dev/null || true
    [[ -w "$1" ]]
}
if [[ -z "${CCACHE_DISABLE:-}" ]] && command -v ccache >/dev/null 2>&1; then
    _cc_dir="${CCACHE_DIR:-${XDG_CACHE_HOME:-${HOME}/.cache}/ccache}"
    if ! _ccache_dir_writable "${_cc_dir}"; then
        _cc_user_dir="${XDG_CACHE_HOME:-${HOME}/.cache}/ccache"
        if [[ "${_cc_user_dir}" != "${_cc_dir}" ]] && _ccache_dir_writable "${_cc_user_dir}"; then
            echo "[WARN] ccache dir '${_cc_dir}' is not writable; using '${_cc_user_dir}'." >&2
            export CCACHE_DIR="${_cc_user_dir}"
        else
            echo "[WARN] ccache dir '${_cc_dir}' is not writable; setting CCACHE_DISABLE=1." >&2
            export CCACHE_DISABLE=1
        fi
    fi
fi

mkdir -p "${OUTPUT_DIR}"
# 計画の假设: 出力先は小さい tmpfs にしない。tmpfs 時は警告 (明示的に許容する場合のみ続行)。
FS_TYPE="$(df -T "${OUTPUT_DIR}" 2>/dev/null | awk 'NR==2 {print $2}')"
if [[ "${FS_TYPE}" == *"tmpfs"* && "${ALLOW_TMPFS_OUTPUT:-0}" != "1" ]]; then
    echo "[FATAL] OUTPUT_DIR ${OUTPUT_DIR} is on tmpfs (${FS_TYPE}); a large build can exhaust it." >&2
    echo "       Use a real disk, or set ALLOW_TMPFS_OUTPUT=1 to override." >&2
    exit 1
fi

# ── ccache 用の __helpers.h 共通化 ─────────────────────────────────────────────
# Nuitka は binary ごとに異なる __helpers.h を生成し、全モジュールの C がこれを include する。
# このため同一の third-party モジュールでも binary をまたぐと ccache が hit しない。
# deploy/nuitka_ccache_wrapper.sh が、コンパイル直前にこのヘッダを宣言の上位集合
# (tools/generate_nuitka_helpers_header.py の生成物) に置き換える。10 本の MCP サーバーが共有する
# fastapi/pydantic/starlette 等を 1 回だけコンパイルすれば済む (cold の 2 本目以降が約 3 倍速)。
#   * Nuitka が ccache を自分で注入する必要がある。Gentoo の /usr/lib/ccache/bin (gcc が ccache への
#     symlink) では Nuitka が注入を行わず wrapper が呼ばれないため、PATH からその種のディレクトリを外す。
#   * 無効化: NUTKA_HELPERS_CANON=0。ccache 無効時と NUITKA_CCACHE_BINARY 指定済みの場合は何もしない。
_path_without_ccache_masquerade() {
    local -a dirs
    local dir tool target out=""
    IFS=: read -ra dirs <<< "${PATH}"
    for dir in "${dirs[@]}"; do
        local skip=0
        for tool in gcc cc clang; do
            target="$(readlink -f -- "${dir}/${tool}" 2>/dev/null || true)"
            if [[ "$(basename -- "${target:-x}")" == "ccache" ]]; then skip=1; fi
        done
        if (( skip == 0 )); then out="${out:+${out}:}${dir}"; fi
    done
    printf '%s' "${out}"
}

HELPERS_CANON_STATE="off"
if [[ "${NUTKA_HELPERS_CANON:-1}" != "0" && -z "${CCACHE_DISABLE:-}" \
        && -z "${NUITKA_CCACHE_BINARY:-}" ]]; then
    if _real_ccache="$(command -v ccache 2>/dev/null)"; then
        _canon_header="${OUTPUT_DIR}/helpers_canon.h"
        _canon_path="$(_path_without_ccache_masquerade)"
        if ! "${NUTKA_PY[@]}" "${REPO_ROOT}/tools/generate_nuitka_helpers_header.py" \
                --out "${_canon_header}" >/dev/null; then
            echo "[WARN] could not generate the canonical __helpers.h; ccache hits stay per binary." >&2
            HELPERS_CANON_STATE="failed"
        elif ! PATH="${_canon_path}" command -v gcc >/dev/null 2>&1; then
            echo "[WARN] no real gcc outside the ccache masquerade directory; ccache hits stay per binary." >&2
            HELPERS_CANON_STATE="no-gcc"
        else
            export NUITKA_REAL_CCACHE="${_real_ccache}"
            export NUITKA_CANON_HELPERS="${_canon_header}"
            export NUITKA_CCACHE_BINARY="${REPO_ROOT}/deploy/nuitka_ccache_wrapper.sh"
            export PATH="${_canon_path}"
            HELPERS_CANON_STATE="on"
        fi
    fi
fi

# 生成するランチャを置く一時ディレクトリ（ビルド後に削除）。
LAUNCHER_DIR="${OUTPUT_DIR}/.launchers"
# ビルド済みバイナリの一時置き場。全件成功後に swap で BIN_DIR へ入れ替える。
STAGE_DIR="${OUTPUT_DIR}/stage"
mkdir -p "${STAGE_DIR}"
find "${STAGE_DIR}" -mindepth 1 -delete
# 並列ビルドでは各ビルドが自分の結果ファイルとログだけを書く (配列や合計を共有しない)。
RESULT_DIR="${OUTPUT_DIR}/.results"
LOG_DIR="${OUTPUT_DIR}/logs"
mkdir -p "${RESULT_DIR}" "${LOG_DIR}"
find "${RESULT_DIR}" "${LOG_DIR}" -mindepth 1 -delete
BUILT_NAMES=()
mkdir -p "${LAUNCHER_DIR}"
cleanup_launchers() { rm -rf "${LAUNCHER_DIR}"; }
trap cleanup_launchers EXIT

# ── ランチャ生成 ──────────────────────────────────────────────────────────────
# ランチャ (.py) を生成する。ランチャは run_http() を呼ぶだけで、posture ゲートと設定隔離は
# run_http() の共通起動経路で実施される (ランチャ側では再現しない)。
# ランチャのファイル名はコンパイル時にトップレベルモジュール名になる:
#   * agent (cls 空): <name>_launcher.py。単一 main の onefile は名前の dispatch を
#     行わないので、インストール名 agent と違ってもよい (scripts/agent パッケージと
#     衝突しないことも兼ねる)。
#   * MCP: <name>.py。multi-main の onefile は起動名 == main モジュール名で dispatch
#     するため、インストール名 (mcp_<server>) と完全一致が必須 (REQ-005)。
launcher_base_name() {
    local final_name="$1" cls="$2"
    if [[ -z "${cls}" ]]; then
        printf '%s_launcher' "${final_name}"
    else
        printf '%s' "${final_name}"
    fi
}

# multi-main での name dispatch を壊さないため、ランチャのモジュール名が scripts/ の
# 既存パッケージ・モジュールと同名でないことを実行時に検査する (例: mcp_shell が
# scripts/mcp_shell/ として追加されたら import がランチャ自身へ解決される)。
_launcher_collision() {
    local base="$1"
    if [[ -e "${REPO_ROOT}/scripts/${base}.py" || -d "${REPO_ROOT}/scripts/${base}" ]]; then
        echo "[FATAL] launcher module '${base}' collides with an existing scripts/ entry; rename the entry." >&2
        return 1
    fi
}

gen_launcher() {
    local module="$1" final_name="$2" cls="$3" cfg="$4"
    local base
    base="$(launcher_base_name "${final_name}" "${cls}")"
    _launcher_collision "${base}" || return 1
    local dest="${LAUNCHER_DIR}/${base}.py"

    if [[ -z "${cls}" ]]; then
        # agent.repl など main() を呼ぶ種別
        cat > "${dest}" <<EOF
# Auto-generated by build_binaries.sh (nuitka4.x launcher for ${module})
from ${module} import main

if __name__ == "__main__":
    main()
EOF
    else
        # MCP サーバー。設定隔離を import 前に適用し、インスタンス化して run_http() を呼ぶ。
        cat > "${dest}" <<EOF
# Auto-generated by build_binaries.sh (nuitka4.x launcher for ${module})
from shared.config_loader import ConfigLoader

ConfigLoader.restrict_to("${cfg}")

from ${module} import ${cls}  # noqa: E402

if __name__ == "__main__":
    ${cls}().run_http()
EOF
    fi
}

# ── ビルド関数 ────────────────────────────────────────────────────────────────
total_seconds=0
total_bytes=0

# 並列時は背景サブシェルで実行されるため、共有変数は更新せず結果ファイルに書く。
# agent 単独ビルド用 (単一 main)。MCP は build_mcp_group を使う。
build_one() {
    local module="$1" final_name="$2" cls="$3" cfg="$4"
    # gen_launcher と同じ命名規則でランチャを指す (agent は <name>_launcher.py。
    # 単一 main の onefile は名前の dispatch を行わないためインストール名と異な
    # ってもよいが、scripts/agent パッケージとの衝突は naming 規則自体が避けている)。
    local base launcher
    base="$(launcher_base_name "${final_name}" "${cls}")"
    launcher="${LAUNCHER_DIR}/${base}.py"

    echo "--- ビルド: ${module} -> ${final_name} ---"
    gen_launcher "${module}" "${final_name}" "${cls}" "${cfg}"

    # 遅延 import 用の --include-module フラグを構築
    local include_args=()
    local mod
    for mod in "${LAZY_IMPORTS[@]+"${LAZY_IMPORTS[@]}"}"; do
        include_args+=(--include-module="${mod}")
    done

    local args=("${BASE_NUTKA_ARGS[@]+"${BASE_NUTKA_ARGS[@]}"}" "${include_args[@]+"${include_args[@]}"}")
    if [[ -n "${NUTKA_EXTRA_FLAGS}" ]]; then
        # 意図的に単語分割してフラグを渡す
        # shellcheck disable=SC2206
        args+=(${NUTKA_EXTRA_FLAGS})
    fi
    # nuitka4x: --onefile 実行可能はランチャ(.py)を位置引数として対象に。--module は不要。
    args+=(--output-dir="${OUTPUT_DIR}" "${launcher}")

    local start=${SECONDS}
    if ! "${NUTKA_CMD[@]}" "${args[@]}"; then
        echo "[FATAL] Nuitka build failed for ${module}" >&2
        exit 1
    fi
    local elapsed=$(( SECONDS - start ))

    # onefile 出力は nuitka がランチャ名由来の <base>.bin として生成（--onefile の既定名）。
    # 念のため拡張子なし / .so にも対応。
    local produced=""
    local cand
    for cand in "${OUTPUT_DIR}/${base}.bin" "${OUTPUT_DIR}/${base}" "${OUTPUT_DIR}/${final_name}.bin" "${OUTPUT_DIR}/${final_name}" "${OUTPUT_DIR}/${final_name}.so" "${OUTPUT_DIR}/${final_name}".*.so; do
        if [[ -f "${cand}" ]]; then produced="${cand}"; break; fi
    done
    if [[ -z "${produced}" ]]; then
        echo "[FATAL] Expected Nuitka output not found for ${final_name}" >&2
        ls -l "${OUTPUT_DIR}" >&2 || true
        exit 1
    fi

    mv "${produced}" "${STAGE_DIR}/${final_name}"
    chmod 0755 "${STAGE_DIR}/${final_name}"
    python3 "${REPO_ROOT}/tools/manage_binaries.py" write-info \
        --binary "${STAGE_DIR}/${final_name}" --module "${module}" \
        --repo "${REPO_ROOT}" > /dev/null

    local size_bytes size_h
    size_bytes="$(du -sb "${STAGE_DIR}/${final_name}" | cut -f1)"
    size_h="$(du -h "${STAGE_DIR}/${final_name}" | cut -f1)"

    printf '  OK  %-22s module=%-45s build=%4ds size=%s\n' \
        "${final_name}" "${module}" "${elapsed}" "${size_h}"
    printf '%s %s\n' "${elapsed}" "${size_bytes}" > "${RESULT_DIR}/${final_name}.ok"
}

# 選ばれた MCP 群を 1 回の Nuitka 起動 (multi-main) でビルドする。
# 生成された 1 バイナリを各インストール名のハードリンク (cross-device 失敗時だけ
# コピー) で STAGE_DIR に配置し、各名前に write-info と結果ファイルを書く。
# dispatch は起動時のファイル名で行われるため、MCP ランチャ名はインストール名と
# 一致している (REQ-005: 全 main 外の名前で起動すると Nuitka が FATAL で拒否)。
build_mcp_group() {
    local -a entries=("$@")
    local -a mains=() names=() modules=()
    local entry
    for entry in "${entries[@]}"; do
        parse_entry "${entry}"
        gen_launcher "${entry_module}" "${entry_name}" "${entry_cls}" "${entry_cfg}" || return 1
        mains+=(--main="${LAUNCHER_DIR}/${entry_name}.py")
        names+=("${entry_name}")
        modules+=("${entry_module}")
    done

    echo "--- ビルド: MCP ${#names[@]} 本 (multi-main, 1 起動) ---"

    # 遅延 import 用の --include-module フラグを構築
    local include_args=()
    local mod
    for mod in "${LAZY_IMPORTS[@]+"${LAZY_IMPORTS[@]}"}"; do
        include_args+=(--include-module="${mod}")
    done

    local args=("${BASE_NUTKA_ARGS[@]+"${BASE_NUTKA_ARGS[@]}"}" "${include_args[@]+"${include_args[@]}"}")
    if [[ -n "${NUTKA_EXTRA_FLAGS}" ]]; then
        # 意図的に単語分割してフラグを渡す
        # shellcheck disable=SC2206
        args+=(${NUTKA_EXTRA_FLAGS})
    fi
    # nuitka 4.x: 位置 main は 1 本まで。multi-main は --main=PATH の繰り返しで渡す
    # (4.2.2 で実行確認。位置引数を 2 本以上渡すと拒否される)。--module は不要。
    args+=("${mains[@]}" --output-dir="${OUTPUT_DIR}")

    local start=${SECONDS}
    if ! "${NUTKA_CMD[@]}" "${args[@]}"; then
        echo "[FATAL] Nuitka multi-main build failed for: ${names[*]}" >&2
        return 1
    fi
    local elapsed=$(( SECONDS - start ))

    # onefile 成果物は 1 本。名前は渡した main に由来するため各候補名を探す。
    local produced=""
    local cand n
    for n in "${names[@]}"; do
        for cand in "${OUTPUT_DIR}/${n}.bin" "${OUTPUT_DIR}/${n}" "${OUTPUT_DIR}/${n}".*.so; do
            if [[ -f "${cand}" ]]; then produced="${cand}"; break 2; fi
        done
    done
    if [[ -z "${produced}" ]]; then
        echo "[FATAL] Expected Nuitka output not found for: ${names[*]}" >&2
        ls -l "${OUTPUT_DIR}" >&2 || true
        return 1
    fi

    # 1 成果物を各名前のハードリンクで配置。全名前が同一 inode を共有するため
    # ディスク実体は 1 本分。write-info は各名前のファイルに対して書き、記録
    # checksum をそのファイル自身と一致させる。
    local size_bytes size_h first=1
    size_bytes="$(du -sb "${produced}" | cut -f1)"
    size_h="$(du -h "${produced}" | cut -f1)"
    local i module
    for i in "${!names[@]}"; do
        n="${names[$i]}"
        module="${modules[$i]}"
        if ! ln "${produced}" "${STAGE_DIR}/${n}" 2>/dev/null; then
            cp -f "${produced}" "${STAGE_DIR}/${n}"
        fi
        chmod 0755 "${STAGE_DIR}/${n}"
        if ! python3 "${REPO_ROOT}/tools/manage_binaries.py" write-info \
                --binary "${STAGE_DIR}/${n}" --module "${module}" \
                --repo "${REPO_ROOT}" > /dev/null; then
            echo "[FATAL] write-info failed for ${n}" >&2
            return 1
        fi
        printf '  OK  %-22s module=%-45s build=%4ds size=%s\n' \
            "${n}" "${module}" "${elapsed}" "${size_h}"
        # 時間・サイズは共有成果物 1 本分を最初の名前にだけ記録する (10 重計上防止)。
        # 他の名前の .ok は成否の証憑として 0 を書く。
        if (( first )); then
            printf '%s %s\n' "${elapsed}" "${size_bytes}" > "${RESULT_DIR}/${n}.ok"
            first=0
        else
            printf '0 0\n' > "${RESULT_DIR}/${n}.ok"
        fi
    done
    rm -f "${produced}"
}

# ENTRIES の 1 行を module / final_name / cls / cfg に分解する。
parse_entry() {
    entry_module="${1%%:*}"
    local rest="${1#*:}"
    entry_name="${rest%%:*}"
    rest="${rest#*:}"
    entry_cls="${rest%%:*}"
    entry_cfg="${rest#*:}"
}

selected() {
    [[ -z "${BUILD_ONLY}" || " ${BUILD_ONLY} " == *" $1 "* ]]
}

# ── メイン ────────────────────────────────────────────────────────────────────
echo "=== build_binaries.sh: Nuitka --onefile ビルド開始 ==="
echo "  BIN_DIR     : ${BIN_DIR}"
echo "  OUTPUT_DIR  : ${OUTPUT_DIR} (${FS_TYPE:-unknown})"
echo "  NUTKA_CMD   : ${NUTKA_CMD[*]}"
echo "  NUTKA_JOBS  : ${NUTKA_JOBS} (cpu threads: ${_cpu_threads})"
echo "  NUTKA_PARALLEL: ${NUTKA_PARALLEL}"
echo "  HELPERS_CANON: ${HELPERS_CANON_STATE}"
[[ -n "${NUTKA_EXTRA_FLAGS}" ]] && echo "  EXTRA FLAGS : ${NUTKA_EXTRA_FLAGS}"
echo "  エントリ     : agent 1 + MCP ${#ENTRIES[@]} (選ばれた MCP は 1 起動にまとまる)"
echo ""

wall_start=${SECONDS}
failed=0

# 選択: agent は単独ビルド、MCP は選ばれた分だけ 1 回の multi-main にまとめる。
selected_agent=""
parse_entry "${AGENT_ENTRY[0]}"
if selected "${entry_name}"; then
    selected_agent="${AGENT_ENTRY[0]}"
fi
declare -a selected_mcp=()
for entry in "${ENTRIES[@]}"; do
    parse_entry "${entry}"
    if selected "${entry_name}"; then
        selected_mcp+=("${entry}")
    fi
done
built=0
[[ -n "${selected_agent}" ]] && built=$(( built + 1 ))
built=$(( built + ${#selected_mcp[@]} ))
if (( built == 0 )); then
    echo "[FATAL] BUILD_ONLY='${BUILD_ONLY}' matched no entry." >&2
    exit 1
fi

MCP_GROUP_LOG="${LOG_DIR}/mcp_group.log"
agent_log=""

if (( NUTKA_PARALLEL == 1 )); then
    # 直列: agent → MCP グループ。
    if [[ -n "${selected_agent}" ]]; then
        parse_entry "${selected_agent}"
        build_one "${entry_module}" "${entry_name}" "${entry_cls}" "${entry_cfg}"
    fi
    if (( ${#selected_mcp[@]} > 0 )); then
        build_mcp_group "${selected_mcp[@]}" || failed=1
    fi
else
    # agent ビルドと MCP グループを重ねる (同時起動は最大 2)。
    if [[ -n "${selected_agent}" ]]; then
        parse_entry "${selected_agent}"
        agent_log="${LOG_DIR}/${entry_name}.log"
        echo "--- ビルド開始: ${entry_name} (log: ${agent_log}) ---"
        build_one "${entry_module}" "${entry_name}" "${entry_cls}" "${entry_cfg}" \
            > "${agent_log}" 2>&1 &
    fi
    if (( ${#selected_mcp[@]} > 0 )); then
        echo "--- ビルド開始: MCP ${#selected_mcp[@]} 本 (log: ${MCP_GROUP_LOG}) ---"
        build_mcp_group "${selected_mcp[@]}" > "${MCP_GROUP_LOG}" 2>&1 &
    fi
    while (( $(jobs -rp | wc -l) > 0 )); do
        wait -n || failed=1
    done
fi

# 結果を選択順 (agent, ENTRIES 順の MCP) に集める。結果ファイルが無いビルドは
# 失敗として扱う (multi-main は全名前成功か全失敗かのどちらか)。
declare -a selected_all=()
[[ -n "${selected_agent}" ]] && selected_all+=("${selected_agent}")
(( ${#selected_mcp[@]} > 0 )) && selected_all+=("${selected_mcp[@]}")
mcp_ok_printed=0
for entry in "${selected_all[@]}"; do
    parse_entry "${entry}"
    if [[ -z "${entry_cls}" ]]; then
        log="${agent_log:-${LOG_DIR}/${entry_name}.log}"
    else
        log="${MCP_GROUP_LOG}"
    fi
    if [[ -f "${RESULT_DIR}/${entry_name}.ok" ]]; then
        read -r _elapsed _bytes < "${RESULT_DIR}/${entry_name}.ok"
        BUILT_NAMES+=("${entry_name}")
        total_seconds=$(( total_seconds + _elapsed ))
        total_bytes=$(( total_bytes + _bytes ))
        # 並列時の OK 行はビルドログ側にある。agent ログは該当名前で、グループ
        # ログは MCP の先頭名前で 1 回だけ表示する (10 重表示防止)。
        if (( NUTKA_PARALLEL > 1 )); then
            if [[ -z "${entry_cls}" ]] && [[ -n "${agent_log}" ]]; then
                grep -h '^  OK  ' "${agent_log}" || true
            elif [[ -n "${entry_cls}" ]] && (( mcp_ok_printed == 0 )); then
                grep -h '^  OK  ' "${MCP_GROUP_LOG}" || true
                mcp_ok_printed=1
            fi
        fi
    else
        if [[ -f "${log}" ]]; then
            echo "[FATAL] build failed: ${entry_name} (last lines of ${log})" >&2
            tail -n 40 "${log}" >&2
        else
            echo "[FATAL] build failed: ${entry_name}" >&2
        fi
        failed=1
    fi
done
if (( failed != 0 )); then
    echo "[FATAL] at least one binary failed to build; ${BIN_DIR} was not touched." >&2
    exit 1
fi
wall_seconds=$(( SECONDS - wall_start ))

# スモークテスト: 入れ替え前に各バイナリを --help で起動し、import 失敗 (除外パターンによる
# モジュール欠落など、ビルドは成功するが起動できない不具合) を検出する。config や認証 env
# の不足による失敗は対象外 (ImportError / ModuleNotFoundError だけを失敗とする)。
for smoke_name in "${BUILT_NAMES[@]}"; do
    smoke_out="$(LLMAGENT_CONFIG_DIR="${REPO_ROOT}/config" timeout 120 "${STAGE_DIR}/${smoke_name}" --help 2>&1 < /dev/null || true)"
    if grep -qE '^(ImportError|ModuleNotFoundError)' <<< "${smoke_out}"; then
        echo "[FATAL] smoke test failed: ${smoke_name} cannot import a module; ${BIN_DIR} was not touched." >&2
        tail -n 8 <<< "${smoke_out}" >&2
        exit 1
    fi
done

# 要求した全バイナリのビルドが成功した後にだけ BIN_DIR へ入れ替える (ビルド途中の失敗では BIN_DIR は不変)。
# 入れ替えは 1 ファイルずつで、失敗時は前の一式へ戻す。戻しも失敗した場合は混在し得るため、.prev から --rollback で戻す。
echo "--- swap: ${STAGE_DIR} -> ${BIN_DIR} ---"
if ! python3 "${REPO_ROOT}/tools/manage_binaries.py" swap \
        --stage-dir "${STAGE_DIR}" --bin-dir "${BIN_DIR}" \
        --names "${BUILT_NAMES[*]}" --consume; then
    echo "[FATAL] swap failed; ${BIN_DIR} may hold a mixed set if the tool reported one above; the previous set is in ${BIN_DIR}.prev (bash deploy/build_binaries.sh --rollback)." >&2
    exit 1
fi

echo ""
echo "=== build_binaries.sh: 完了 (${built} 本) ==="
# 総ビルド時間 (秒) と総サイズ (人間が読みやすい形式) を出力。Plan の Execution Status 用に利用。
awk -v secs="${total_seconds}" -v bytes="${total_bytes}" 'BEGIN {
    split("B KiB MiB GiB TiB", u, " ");
    s = bytes; i = 1;
    while (s >= 1024 && i < 5) { s /= 1024; i++; }
    printf "  総ビルド時間 : %d 秒 (各バイナリの合計)\n", secs;
    printf "  総サイズ     : %.1f %s (%d バイト)\n", s, u[i], bytes;
}'
echo "  壁時間       : ${wall_seconds} 秒 (並列数 ${NUTKA_PARALLEL})"
echo ""
echo "配置先: ${BIN_DIR}/"
echo "入れ替え前の一式: ${BIN_DIR}.prev (戻すには bash deploy/build_binaries.sh --rollback)"
