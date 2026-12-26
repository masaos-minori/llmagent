#!/bin/bash
# build_modules.sh
# scripts/ 配下の first-party package を 1 つずつ Nuitka `--module` で拡張モジュール
# (<pkg>.<abi>.so) にビルドし、staging ディレクトリへ置く。第三者 package は
# コンパイルしない。/opt/llm へは配置しない。
#
# 実行前提 (build host のみ): uv、Python 3.14 (Python.h あり)、C コンパイラ、git
#
# 使用例:
#   bash deploy/build_modules.sh                 # 変更のある package だけビルド
#   bash deploy/build_modules.sh --force         # 全 package を再ビルド
#   bash deploy/build_modules.sh shared db       # 指定した package だけビルド
#   MODULES_STAGE_DIR=/data/stage NUTKA_JOBS=2 bash deploy/build_modules.sh
#   BUILD_VENV=/data/build-venv bash deploy/build_modules.sh
#
# package 内のデータファイルは <stage>/<pkg>/ へ複製する。各 package の横に <pkg>.<abi>.so.build-info.json と <pkg>.stamp を書く。package の
# git tree、uv.lock、Nuitka 版がすべて同じで未コミットの変更が無ければ再ビルドしない。
# 最後に staging の module だけで import できることを確認する (smoke check)。
# smoke check は全 entry の target を import するため、staging には全 package が要る。

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# SOURCE_ROOT はテスト用の上書き。scripts/ と uv.lock を持つ git 作業ツリー。
SOURCE_ROOT="${SOURCE_ROOT:-${REPO_ROOT}}"

FORCE=0
PACKAGES=()
for arg in "$@"; do
    case "${arg}" in
        --force) FORCE=1 ;;
        -h|--help) sed -n '2,/^set -euo/{/^set -euo/!p}' "${BASH_SOURCE[0]}"; exit 0 ;;
        *)
            if [[ ! "${arg}" =~ ^[A-Za-z_][A-Za-z0-9_]*$ || ! -f "${SOURCE_ROOT}/scripts/${arg}/__init__.py" ]]; then
                echo "[FATAL] not a package under scripts/: ${arg}" >&2
                exit 2
            fi
            PACKAGES+=("${arg}")
            ;;
    esac
done
if (( ${#PACKAGES[@]} == 0 )); then
    for init in "${SOURCE_ROOT}"/scripts/*/__init__.py; do
        [[ -f "${init}" ]] && PACKAGES+=("$(basename "$(dirname "${init}")")")
    done
fi
if (( ${#PACKAGES[@]} == 0 )); then
    echo "[FATAL] no package found under ${SOURCE_ROOT}/scripts" >&2
    exit 1
fi

STAGE_DIR="$(realpath -m "${MODULES_STAGE_DIR:-${XDG_CACHE_HOME:-${HOME}/.cache}/llmagent-modules/stage}")"
case "${STAGE_DIR}/" in
    /opt/llm/*)
        echo "[FATAL] the staging directory must not be under /opt/llm: ${STAGE_DIR}" >&2
        exit 1
        ;;
esac
WORK_DIR="${STAGE_DIR}/.work"
mkdir -p "${WORK_DIR}"

# ── ビルド環境 ────────────────────────────────────────────────────────────────
command -v uv >/dev/null 2>&1 || { echo "[FATAL] uv not found. Install uv first." >&2; exit 1; }
export PYTHONPATH="${SOURCE_ROOT}/scripts${PYTHONPATH:+:${PYTHONPATH}}"
export UV_NO_DEV="${UV_NO_DEV:-1}"
export UV_SYSTEM_CERTS="${UV_SYSTEM_CERTS:-true}"

_py_has_headers() {
    "$1" -c 'import os, sys, sysconfig; sys.exit(0 if os.path.exists(os.path.join(sysconfig.get_paths()["include"], "Python.h")) else 1)' 2>/dev/null
}
if [[ -z "${UV_PYTHON:-}" ]]; then
    _default_py="$(uv python find 2>/dev/null || true)"
    if [[ -n "${_default_py}" ]] && ! _py_has_headers "${_default_py}"; then
        for _cand in "$(uv python dir 2>/dev/null)"/cpython-3.1[3-9]*/bin/python3.*; do
            if [[ -x "${_cand}" ]] && _py_has_headers "${_cand}"; then
                export UV_PYTHON="${_cand}"
                echo "[INFO] ${_default_py} has no Python.h; using uv-managed ${UV_PYTHON}." >&2
                break
            fi
        done
    fi
fi
export UV_PROJECT_ENVIRONMENT="${UV_PROJECT_ENVIRONMENT:-${BUILD_VENV:-${XDG_CACHE_HOME:-${HOME}/.cache}/llmagent-build-venv}}"

cd "${REPO_ROOT}"
if ! uv sync --frozen --no-dev --group build >/dev/null; then
    echo "[FATAL] could not prepare the build venv ${UV_PROJECT_ENVIRONMENT} (uv sync --frozen --no-dev --group build)." >&2
    exit 1
fi
# build グループの版だけを使う (stamp にこの版を記録するため --with の代替経路は持たない)。
if ! _version="$(uv run --group build nuitka --version 2>/dev/null)"; then
    echo "[FATAL] nuitka not available (uv run --group build nuitka)." >&2
    exit 1
fi
NUITKA_VERSION_LINE="${_version%%$'\n'*}"

_ccache_dir_writable() {
    mkdir -p "$1" 2>/dev/null || true
    [[ -w "$1" ]]
}
if [[ -z "${CCACHE_DISABLE:-}" ]] && command -v ccache >/dev/null 2>&1; then
    _cc_dir="${CCACHE_DIR:-${XDG_CACHE_HOME:-${HOME}/.cache}/ccache}"
    if ! _ccache_dir_writable "${_cc_dir}"; then
        echo "[WARN] ccache dir '${_cc_dir}' is not writable; setting CCACHE_DISABLE=1." >&2
        export CCACHE_DISABLE=1
    fi
fi

# 同時にビルドする package は 1 つ (デプロイ先の RAM が小さいため)。
NUTKA_JOBS="${NUTKA_JOBS:-$(nproc 2>/dev/null || echo 2)}"
LOCK_SHA="$(sha256sum "${SOURCE_ROOT}/uv.lock" | cut -d' ' -f1)"

_stamp() {
    local pkg="$1" tree dirty
    tree="$(git -C "${SOURCE_ROOT}" rev-parse --verify -q "HEAD:scripts/${pkg}" || echo none)"
    dirty="$(git -C "${SOURCE_ROOT}" status --porcelain -- "scripts/${pkg}")"
    printf 'tree=%s\nlock=%s\nnuitka=%s\n' "${tree}" "${LOCK_SHA}" "${NUITKA_VERSION_LINE}"
    [[ -z "${dirty}" ]] || echo "dirty=1"
}

_has_module() {
    compgen -G "${STAGE_DIR}/$1.*.so" >/dev/null
}

_build_package() {
    local pkg="$1" stamp="$2" out="${WORK_DIR}/$1" built
    rm -rf "${out}"
    mkdir -p "${out}"
    echo "[INFO] building ${pkg}"
    if ! uv run --group build nuitka --module "${SOURCE_ROOT}/scripts/${pkg}" \
        --include-package="${pkg}" --output-dir="${out}" --remove-output \
        --jobs="${NUTKA_JOBS}"; then
        rm -rf "${out}"
        echo "[FATAL] build failed for package ${pkg}; the previous module is kept." >&2
        exit 1
    fi
    built="$(compgen -G "${out}/${pkg}.*.so" || true)"
    if [[ -z "${built}" || "${built}" == *$'\n'* ]]; then
        rm -rf "${out}"
        echo "[FATAL] expected one extension module for ${pkg}, got: ${built:-none}" >&2
        exit 1
    fi
    rm -f "${STAGE_DIR}/${pkg}".*.so "${STAGE_DIR}/${pkg}".*.so.build-info.json "${STAGE_DIR}/${pkg}.stamp"
    mv "${built}" "${STAGE_DIR}/"
    python3 "${REPO_ROOT}/tools/manage_binaries.py" write-info \
        --binary "${STAGE_DIR}/$(basename "${built}")" --module "${pkg}" --repo "${SOURCE_ROOT}" >/dev/null
    printf '%s\n' "${stamp}" >"${STAGE_DIR}/${pkg}.stamp"
    rm -rf "${out}"
}

BUILT=0
SKIPPED=0
SECONDS=0
for pkg in "${PACKAGES[@]}"; do
    stamp="$(_stamp "${pkg}")"
    if (( FORCE == 0 )) && [[ "${stamp}" != *"dirty=1"* ]] && _has_module "${pkg}" \
        && [[ -f "${STAGE_DIR}/${pkg}.stamp" && "$(cat "${STAGE_DIR}/${pkg}.stamp")" == "${stamp}" ]]; then
        echo "[INFO] ${pkg}: unchanged, skipped"
        SKIPPED=$((SKIPPED + 1))
        continue
    fi
    _build_package "${pkg}" "${stamp}"
    BUILT=$((BUILT + 1))
done
rmdir "${WORK_DIR}" 2>/dev/null || true

# --module はデータファイルを含めない。package 内の .py 以外 (eventbus/schema.sql など) は
# module の __file__ の隣から読まれるため、<stage>/<pkg>/ へ複製する。
for pkg in "${PACKAGES[@]}"; do
    rm -rf "${STAGE_DIR:?}/${pkg}"
    while IFS= read -r -d '' data; do
        rel="${data#"${SOURCE_ROOT}/scripts/"}"
        mkdir -p "${STAGE_DIR}/$(dirname "${rel}")"
        cp "${data}" "${STAGE_DIR}/${rel}"
    done < <(find "${SOURCE_ROOT}/scripts/${pkg}" -type f ! -name '*.py' ! -name '*.pyc' \
        ! -name '*.pyi' ! -name '*.md' ! -path '*/__pycache__/*' -print0)
done

# ── smoke check: repository の scripts/ を外し、staging の module だけで import する ──
SMOKE_PY="$(cat <<'SMOKE_PY'
import glob
import importlib
import os
import re
import sys

stage, scripts = (os.path.realpath(p) for p in sys.argv[1:3])
sys.path = [stage] + [p for p in sys.path if os.path.realpath(p or ".") != scripts]
# MCP server の import は config の ${ENV:X} を解決する。未設定のものはダミー値にする。
config_dir = os.environ.get("LLMAGENT_CONFIG_DIR", "")
for path in glob.glob(os.path.join(config_dir, "*.toml")) if config_dir else []:
    with open(path, encoding="utf-8") as handle:
        for name in re.findall(r"\$\{ENV:([A-Za-z_][A-Za-z0-9_]*)\}", handle.read()):
            os.environ.setdefault(name, "smoke-check")
failures = importlib.import_module("entrypoints.dispatch").check_imports()
for name in sys.argv[3:]:
    loaded = getattr(importlib.import_module(name), "__file__", None) or ""
    if not os.path.realpath(loaded).startswith(stage + os.sep):
        failures.append(f"{name}: loaded from outside the staging directory: {loaded}")
for line in failures:
    print(line, file=sys.stderr)
sys.exit(1 if failures else 0)
SMOKE_PY
)"
# コンパイル済み module は config/ と registry/ を sys.argv[0] の位置から探すため、
# smoke check では repository のものを明示する。
if ! LLMAGENT_CONFIG_DIR="${SOURCE_ROOT}/config" LLMAGENT_REGISTRY_DIR="${SOURCE_ROOT}/registry" \
    LLMAGENT_REPO_ROOT="${SOURCE_ROOT}" \
    uv run --group build python -I -c "${SMOKE_PY}" "${STAGE_DIR}" "${SOURCE_ROOT}/scripts" "${PACKAGES[@]}"; then
    echo "[FATAL] smoke check failed for the staged modules in ${STAGE_DIR}." >&2
    exit 1
fi

echo "[INFO] build_modules: built ${BUILT}, skipped ${SKIPPED}, wall time ${SECONDS} s (stage: ${STAGE_DIR})"
