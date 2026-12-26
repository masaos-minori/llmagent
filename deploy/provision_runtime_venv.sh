#!/bin/bash
# provision_runtime_venv.sh
# module build を動かす実行環境を <root> に用意する: <root>/python に .python-version の
# uv 管理 CPython、<root>/venv に uv.lock の実行時依存だけ (dev group と本体は入れない)。
# package index への network 接続が要る。/opt/llm への実行はデプロイ操作にあたる。
#
# 使用例:
#   bash deploy/provision_runtime_venv.sh                       # <root> = /opt/llm
#   LLMAGENT_ROOT=/tmp/llm-root bash deploy/provision_runtime_venv.sh

set -euo pipefail
# <root> 以下は信頼される実行環境なので、呼び出し元の umask に従わない。
umask 022

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# SOURCE_ROOT はテスト用の上書き。pyproject.toml, uv.lock, .python-version を持つ。
SOURCE_ROOT="${SOURCE_ROOT:-${REPO_ROOT}}"
ROOT="$(realpath -m "${LLMAGENT_ROOT:-/opt/llm}")"

command -v uv >/dev/null 2>&1 || { echo "[FATAL] uv not found. Install uv first." >&2; exit 1; }
VERSION="$(tr -d '[:space:]' <"${SOURCE_ROOT}/.python-version")"
export UV_SYSTEM_CERTS="${UV_SYSTEM_CERTS:-true}"
export UV_PYTHON_INSTALL_DIR="${ROOT}/python"

mkdir -p "${ROOT}"
# <root> に書けると venv や modules を丸ごと差し替えられる。
owner="$(stat -c %u "${ROOT}")"
if [[ "${owner}" != "0" && "${owner}" != "$(id -u)" ]]; then
    echo "[FATAL] ${ROOT} is owned by another user (uid ${owner})." >&2
    exit 1
fi
chmod go-w "${ROOT}"
cd "${SOURCE_ROOT}"
uv python install --no-bin "${VERSION}"
python="$(uv python find --managed-python "${VERSION}")"
case "${python}" in
    "${ROOT}/python/"*) ;;
    *)
        echo "[FATAL] the interpreter is not under ${ROOT}/python: ${python}" >&2
        exit 1
        ;;
esac

# 既存の venv には lock 外のファイルや改変が残り得るため、毎回空の場所に作り直し、
# 検査に通ってから差し替える (失敗時は今の venv を残す)。venv/bin の console script は
# 作成時の path を指すが、stub は venv/bin/python だけを使う。
# copy: venv がユーザーの uv cache とファイルを共有しないようにする。
NEW="${ROOT}/venv.new"
OLD="${ROOT}/venv.old"
rm -rf "${NEW}" "${OLD}"
UV_PROJECT_ENVIRONMENT="${NEW}" UV_LINK_MODE=copy \
    uv sync --frozen --no-dev --no-install-project --python "${python}"

required="$(mktemp)"
trap 'rm -rf "${required}" "${NEW}"' EXIT
uv export --frozen --no-dev --no-emit-project --no-hashes --no-header --no-annotate >"${required}"

VERIFY_PY="$(cat <<'VERIFY_PY'
import importlib.metadata
import re
import sys

version, required_path = sys.argv[1:3]


def normalize(name):
    return re.sub(r"[-_.]+", "-", name).lower()


actual = f"{sys.version_info.major}.{sys.version_info.minor}"
if actual != ".".join(version.split(".")[:2]):
    sys.exit(f"[FATAL] interpreter {actual} differs from .python-version {version}")
allowed = set()
with open(required_path, encoding="utf-8") as handle:
    for line in handle:
        name = re.split(r"[\s=;\[<>@]", line.strip(), maxsplit=1)[0]
        if name and not name.startswith(("#", "-")):
            allowed.add(normalize(name))
extra = sorted(
    {normalize(d.metadata["Name"]) for d in importlib.metadata.distributions()} - allowed
)
if extra:
    sys.exit(f"[FATAL] packages outside the locked runtime set: {', '.join(extra)}")
VERIFY_PY
)"
chmod -R go-w "${NEW}" "${ROOT}/python"
"${NEW}/bin/python" -I -c "${VERIFY_PY}" "${VERSION}" "${required}"

if [[ -e "${ROOT}/venv" ]]; then
    mv "${ROOT}/venv" "${OLD}"
fi
mv "${NEW}" "${ROOT}/venv"
rm -rf "${OLD}"
echo "[INFO] runtime venv ready: ${ROOT}/venv (python ${VERSION})"
