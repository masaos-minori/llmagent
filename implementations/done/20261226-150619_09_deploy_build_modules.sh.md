## Goal
Create the module build script: one Nuitka `--module` build per first-party package into a staging directory, build info per module, incremental skip, an isolated smoke import, and a wall-time line (`REQ-004`: per-package build; `REQ-005`: skip unchanged packages; `REQ-006`: smoke check off the repository source).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `deploy/build_modules.sh` and its companion test `tests/deploy/test_build_modules_script.py`.

## Assumptions
- The build venv carries the editable install of the project, whose `.pth` adds the repository `scripts/` to `sys.path` (Plan Design D7); the smoke check must remove it.
- `python3 tools/manage_binaries.py write-info --binary PATH --module NAME --repo DIR` accepts a `.so` path and writes `<path>.build-info.json` (`write_info` in `tools/manage_binaries.py` does no name check).
- Nuitka `--module` on a package writes `<pkg>.cpython-<abi>.so` (and a `.pyi`) into `--output-dir` (prototype, Plan Background).
- `deploy/deploy.sh` does not copy this script, so it is never installed under `/opt/llm`.

## Design decisions
- Packages: every `scripts/<name>/` with an `__init__.py`, or the names given as arguments; an argument that is not such a package exits 2. `--force` ignores the stamps. Packages build one after another (3.7 GB RAM on the deploy host).
- Environment, reused from `deploy/build_binaries.sh`: `UV_NO_DEV=1`, `UV_SYSTEM_CERTS`, the `Python.h` check that switches `UV_PYTHON`, `UV_PROJECT_ENVIRONMENT` defaulting to `${BUILD_VENV:-${XDG_CACHE_HOME:-${HOME}/.cache}/llmagent-build-venv}`, the exact sync `uv sync --frozen --no-dev --group build`, the writable-ccache check, `NUTKA_JOBS` (default `nproc`), and `PYTHONPATH` with the repository `scripts/`. Nuitka is `uv run --group build nuitka`; no `--with` fallback, because the stamp records the build-group version.
- Paths: `SOURCE_ROOT` (new) (default: the repository root, for tests) holds `scripts/` and `uv.lock`; `MODULES_STAGE_DIR` (new) defaults to `${XDG_CACHE_HOME:-${HOME}/.cache}/llmagent-modules/stage`. A staging path that resolves under `/opt/llm` exits 1 before any build.
- Stamp per package (`<stage>/<pkg>.stamp`): `tree=<git -C SOURCE_ROOT rev-parse HEAD:scripts/<pkg>>`, `lock=<sha256 of uv.lock>`, `nuitka=<first line of nuitka --version>`. A package is skipped only when its `.so` exists, the stamp file equals the computed one, and `git status --porcelain -- scripts/<pkg>` is empty; a dirty package always builds and its stamp is written with `dirty=1`, which never matches.
- Build of one package: `nuitka --module "${SOURCE_ROOT}/scripts/<pkg>" --include-package=<pkg> --output-dir=<stage>/.work/<pkg> --remove-output --jobs=<N>`; on success move `<pkg>.*.so` into the staging directory (same filesystem), replacing the old one, run `write-info`, write the stamp, and remove the work directory. On failure remove the work directory, keep the previous module, and exit 1 naming the package.
- Smoke check after the builds (also when every package was skipped): `uv run --group build python -I -c "$SMOKE_PY" <stage> <SOURCE_ROOT>/scripts <pkg>...`, where the heredoc `SMOKE_PY` (new) drops every `sys.path` entry that resolves to the given scripts directory, inserts the staging directory first, imports `entrypoints.dispatch` and runs `check_imports()`, imports each listed package, and fails when a failure is reported or a package's `__file__` is not inside the staging directory. The smoke call gets LLMAGENT_CONFIG_DIR, LLMAGENT_REGISTRY_DIR, and LLMAGENT_REPO_ROOT pointing into the source tree, because compiled modules resolve these directories from `sys.argv[0]` (`scripts/shared/runtime_paths.py`). The smoke code also gives every unset `${ENV:NAME}` variable of those config files a dummy value, because the MCP server modules resolve them at import. A failing smoke check exits 1.
- Output: `[INFO] build_modules: built N, skipped M, wall time S s` at the end, from the bash SECONDS variable.

## Alternatives considered
- A Python build driver under `tools/`: rejected for this Plan; the existing build scripts are bash and reuse the same environment handling, and a new tool would add a `tools/TOOL_DESCRIPTIONS.md` row outside the frozen target list.
- Parallel package builds: rejected, memory on the deploy host (Plan Risks).

## Implementation
### Target file
`deploy/build_modules.sh` (new)

### Procedure
1. Write the header comment (purpose, prerequisites, usage examples with `--force`, package names, `MODULES_STAGE_DIR` (new), `NUTKA_JOBS`, BUILD_VENV), `set -euo pipefail`, and `REPO_ROOT` from the script location.
2. Parse arguments (`--force`, `-h`/`--help`, package names); resolve `SOURCE_ROOT` (new) and the package list; reject unknown names with exit 2.
3. Resolve and check the staging directory; refuse `/opt/llm`; create it and its `.work` directory.
4. Copy the environment preparation of `deploy/build_binaries.sh`: `uv` presence check, the `Python.h` switch, `UV_NO_DEV`, `UV_SYSTEM_CERTS`, `UV_PROJECT_ENVIRONMENT`, the `uv sync`, and then the Nuitka resolution with `--version`; then the ccache check.
5. For each package: compute the stamp, skip or build per Design decisions, count built and skipped.
6. Run the smoke check with the `SMOKE_PY` (new) heredoc.
7. Print the summary line and exit 0.

### Method
- Write the heredoc with a quoted delimiter (`<<'SMOKE_PY'`) into a variable with `SMOKE_PY="$(cat <<'SMOKE_PY' ... SMOKE_PY)"`, so the companion test can extract and run it.
- Comments in the script follow the existing build scripts (Japanese comments are used there); log lines are English, as in `deploy/build_binaries.sh`.

### Details
- `sha256sum "${SOURCE_ROOT}/uv.lock" | cut -d' ' -f1` for the lock hash.
- `realpath -m` for the staging path check.

### Companion test files
- `tests/deploy/test_build_modules_script.py` (new)
  - Procedure: build a temporary `SOURCE_ROOT` (new) git repository with two packages and `uv.lock`; run the script with a stub `uv` on `PATH` in the style of `_STUB_UV` of `tests/tools/test_build_binaries_script.py` (logs `sync`, answers `--version`, writes `<pkg>.cpython-314-x86_64-linux-gnu.so` for `--module`, fails for a package in `FAIL_PKGS` (new), fails the smoke call when `SMOKE_FAIL` (new) is set); assert one build per package, staging-only output, a `.build-info.json` per module, the summary line, the sync logged before the `--version` call, a second run building nothing, a committed change in one package rebuilding only it, an uncommitted change rebuilding it, `--force` rebuilding all, an unknown package name exiting 2, a failing package exiting 1 with the previous module kept, a failing smoke call exiting 1, and `MODULES_STAGE_DIR=/opt/llm/x` exiting 1 before any build; extract the `SMOKE_PY` (new) heredoc and run it with the real `python3 -I -c` against temporary pure-Python packages: success when every package lies in the stage, failure when a package is only in the scripts directory, and failure when `check_imports()` returns a failure.
  - Validation: `uv run pytest tests/deploy/test_build_modules_script.py -q`; `tests/deploy` is in the mypy `files` of `pyproject.toml`, so mypy covers it.

## Compatibility considerations
- No existing script or binary changes; the staging directory is new and outside `/opt/llm`.

## Security considerations
- The script writes only under the staging directory and refuses `/opt/llm`; it runs no `sudo`.
- The smoke heredoc runs with `-I`, so `PYTHONPATH` and the working directory do not inject modules.

## Rollback considerations
N/A: revert the commit; delete the staging directory if a build ran.

## Validation plan
- `uv run pytest tests/deploy/test_build_modules_script.py -q`, `bash -n deploy/build_modules.sh`, ruff and mypy on the test module.
- On the deploy host (Plan Phase 4): `bash deploy/build_modules.sh --force`, then an unchanged run and a run after a one-file edit.

## Completion criteria
- The stubbed tests pass, the script is syntactically valid, and a real cold build stages eight modules, passes the smoke check, and prints the wall time.

## Out of Scope
- Placing the staged modules anywhere else (binmod003).

- The onefile build scripts (`deploy/build_binaries.sh`, `deploy/build_eventbus_binary.sh`, `deploy/build_llmctl_binary.sh`), `deploy/deploy.sh`, the service scripts, and anything under `/opt/llm` stay unchanged (Plan Scope).
- The launcher stub, the runtime venv, artifact placement, and freshness of the deployed set belong to binmod002 and binmod003.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write `deploy/build_modules.sh` per Procedure steps 1-7 | Completed | 20261226-171136 | 20261226-171136 |  |
| 2 | Write the companion tests in `tests/deploy/test_build_modules_script.py` | Completed | 20261226-171136 | 20261226-171136 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) and `bash -n` | Completed | 20261226-171136 | 20261226-171136 |  |
| 4 | Run the cold and incremental builds on the deploy host and record the wall times | N/A | — | — | no documentation row matched this procedure's scope |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-004` (per-package build), `REQ-005` (skip unchanged packages), `REQ-006` (smoke check off the repository source)
- **Source issue**: issues/20261226-134900_binmod001_build-extension-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-141259_binmod001_build-extension-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-150619
- **Related target files**: `deploy/build_modules.sh`, `tests/deploy/test_build_modules_script.py`
