## Goal
- Start every program name through one small native stub on a shared runtime venv, so that no process extracts a payload.
- Provide the step that provisions that venv and its interpreter from the lock file.
- Production is unchanged until the cutover (binmod004).

## Priority
Medium

## Scope
- **In-Scope**: the stub source and its build script; the runtime venv provisioning script; the dispatcher function the stub calls; tests.
- **Out-of-Scope**: `deploy/deploy.sh`, the service scripts, and anything under `/opt/llm` (binmod004 calls the new steps); placement, swap, and rollback of the module set and the program hard links (binmod003); `CommandValidator` and `config/agent.toml`; the onefile builds.
- **Dependencies**: binmod001 is implemented (`scripts/entrypoints/`, `deploy/build_modules.sh`). binmod004 depends on this Plan.

## Background
- A onefile process extracts 263 MB to `/tmp` for one MCP server, and the same server from compiled modules on a plain interpreter used 59.5 MB Pss and no tmpfs (`Operationally observed` 2026-12-26).
- Strict `CommandValidator` accepts only a regular file whose real parent is the allowed binary directory (`Explicit in code`).
- A module build resolves `config/` and `registry/` from `sys.argv[0]` (`Explicit in code`: `scripts/shared/runtime_paths.py`; `Operationally observed` 2026-12-26: the binmod001 smoke check looked for `~/.cache/config` until the directory was passed).
- The host obtains packages from the network at deploy time, and the interpreter is a uv-managed CPython under `/opt/llm` (user decision, 2026-12-26).

## Problem
No runtime exists that can run the compiled modules in production.

## Reason for Change
Prerequisite of the cutover in binmod004.

## Implementation Intent
- The stub derives everything from its own location: `<root>/bin/<name>` runs `<root>/venv/bin/python -I` with the module directory `<root>/modules/current`, resolved once at start.
- It takes no configuration from the environment or from files, and replaces itself with the interpreter (no resident process).
- The dispatcher receives the full invocation path, so the compiled modules find `<root>/config` as the onefile binaries do.
- Provisioning is a separate script that binmod004 adds to the deploy order.

## Requirements
- `REQ-001`: Run through a hard link named `<name>` in `<root>/bin`, the stub execs `<root>/venv/bin/python` in isolated mode on the dispatcher with its own full path and the remaining arguments; the module directory is the real path of `<root>/modules/current`.
- `REQ-002`: When the interpreter is not executable or the module directory is not a directory, the stub exits 127 with a message on stderr that names the missing path.
- `REQ-003`: `PYTHONPATH`, `PYTHONHOME`, the user site, and the working directory of the caller do not change what is imported.
- `REQ-004`: The dispatcher function called by the stub sets `sys.argv[0]` to the invocation path, loads `shared.runtime_paths` before any program runs, and runs the program named by the path's base name.
- `REQ-005`: The provisioning script installs the `.python-version` interpreter under `<root>/python`, syncs `<root>/venv` from the lock without the development group and without the project, removes group and world write permission, and fails when the interpreter version differs or a package outside the locked runtime set is installed.
- `REQ-006`: The build script compiles the stub with warnings as errors into the staging directory and refuses an output under `/opt/llm`.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B
**Implementation route**: procedure - seven target rows (Path B)
**Verification class**: independent - the stub is the executable that strict command confinement trusts, and it isolates the interpreter from the caller's environment

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/entrypoints/dispatch.py` | Add the function the stub calls, taking the invocation path. | Compiled modules resolve their install directories from `sys.argv[0]`. | REQ-004 / AC-4 | `_COMPILED_CONFIG_ROOT = Path(sys.argv[0]).resolve().parent.parent / "config"` in `scripts/shared/runtime_paths.py`; `main` takes only program names | `tests/entrypoints/test_entrypoints_dispatch.py` | Verified |
| `tests/entrypoints/test_entrypoints_dispatch.py` | Add tests of the launch function. | Pins REQ-004. | REQ-004 / AC-4 | Existing dispatcher tests | itself | Verified |
| `deploy/launcher_stub.c` | Create the C launcher stub that execs the runtime interpreter on the dispatcher. | Every program name must start without extraction. | REQ-001, REQ-002, REQ-003 / AC-1, AC-2, AC-3 | No C source exists under `deploy/`; `_inside_allowed_binary_dir` accepts only a regular file in the binary directory | `tests/deploy/test_launcher_stub.py` | Verified |
| `deploy/build_launcher_stub.sh` | Create the build step of the stub. | The stub is built from source in the repository. | REQ-006 / AC-6 | No script compiles C for a program; `deploy/build_modules.sh` fixes the staging directory convention | `tests/deploy/test_launcher_stub.py` | Verified |
| `tests/deploy/test_launcher_stub.py` | Create end-to-end tests of the stub and its build step. | Pins the stub behavior and the validator acceptance. | REQ-001, REQ-002, REQ-003, REQ-006 / AC-1, AC-2, AC-3, AC-6 | `CommandValidator` is constructed directly in `tests/agent/test_http_lifecycle_command_validator.py` | itself | Verified |
| `deploy/provision_runtime_venv.sh` | Create the runtime venv provisioning script. | The host needs the locked third-party packages and interpreter. | REQ-005 / AC-5 | `UV_PROD_FLAGS=(--frozen --no-dev)` in `deploy/deploy.sh`; `.python-version` is `3.14` | `tests/deploy/test_provision_runtime_venv.py` | Verified |
| `tests/deploy/test_provision_runtime_venv.py` | Create tests of the provisioning script with a stubbed `uv`. | Pins REQ-005 without network access. | REQ-005 / AC-5 | Stub pattern of `tests/deploy/test_build_modules_script.py` | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/http_lifecycle_command_validator.py` | The rule hard-linked stub names must satisfy; unchanged. | `tests/deploy/test_launcher_stub.py` |
| `scripts/shared/runtime_paths.py` | Install directories resolved from `sys.argv[0]`; unchanged. | `scripts/entrypoints/dispatch.py` |
| `deploy/build_modules.sh` | Staging directory convention and the `/opt/llm` refusal; unchanged. | `deploy/build_launcher_stub.sh` |
| `deploy/deploy.sh` | `UV_PROD_FLAGS` and the Sudachi dictionary copy; unchanged here. | `deploy/provision_runtime_venv.sh` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A test runs a hard link of the built stub in a temporary root and sees the interpreter (not the stub) as the running executable, the invocation path, and the arguments unchanged.
- `AC-2` (`REQ-002`): A missing interpreter and a missing module directory each give exit 127 and a message naming the path.
- `AC-3` (`REQ-003`): A module planted through `PYTHONPATH` or the working directory is not imported.
- `AC-4` (`REQ-004`): The launch function passes the base name and arguments to `run` with `sys.argv[0]` equal to the path, after `shared.runtime_paths` is imported.
- `AC-5` (`REQ-005`): Script tests show the sync flags, the interpreter location, the permission change, and failure on a version mismatch and on an extra package.
- `AC-6` (`REQ-001`, `REQ-006`): `CommandValidator` in strict mode accepts a hard-linked stub name; the build script writes the binary and refuses `/opt/llm`.
- `AC-7` (`REQ-001` to `REQ-005`): On this host, a temporary root outside `/opt/llm` with a provisioned venv and the staged modules runs `llmctl --check-imports` through the stub with exit 0.

## Tests
- `tests/deploy/test_launcher_stub.py`: compiles the stub with the real C compiler; a temporary root whose `venv/bin/python` links to the test interpreter and whose module directory holds a recording `entrypoints` package.
- `tests/deploy/test_provision_runtime_venv.py`: stubbed `uv` that creates a real empty venv.
- `tests/entrypoints/test_entrypoints_dispatch.py`: the launch function.

## Documentation Impact
N/A: the deployment documents change in binmod004 when the runtime goes into use (Issue Documentation Impact).

## Assumptions
- Resolved from the Issue: the package source is the network and the interpreter is under `<root>/python` (user decision 2026-12-26).
- The Sudachi dictionary copy of `deploy/deploy.sh` stays necessary: a compiled module reads `/opt/llm/dict/system.dic`, and `deploy.sh` already searches `/opt/llm/venv` for its source.
- The module directory is `<root>/modules/current`; binmod003 makes `current` the switch point.
- Adding the provisioning call to `deploy/deploy.sh` is left to binmod004, although the Issue lists the file here: the call would change production deploys before the cutover.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Page sharing with all services running. | A measurement on the host. | binmod004 measures before the onefile scripts are removed. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `deploy/launcher_stub.c` | Create | Low | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `deploy/build_launcher_stub.sh` | Create | Low | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `deploy/provision_runtime_venv.sh` | Create | Low | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `scripts/entrypoints/dispatch.py` | Modify | Low | 1 | High (100% single author) | not applicable (not deployed) |
| `tests/deploy/test_launcher_stub.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not deployed) |
| `tests/deploy/test_provision_runtime_venv.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not deployed) |
| `tests/entrypoints/test_entrypoints_dispatch.py` | Modify | Low | 1 | High (100% single author) | not applicable (not deployed) |

## Design
- **D1. Stub derives the root from `/proc/self/exe`.** A hard link reports the name it was run as. Alternatives: a compiled-in `/opt/llm` (rejected: untestable without writing there); an environment variable (rejected: it would redirect what is imported).
- **D2. Bootstrap with `-c`.** A compiled submodule has no code object for `-m`. The bootstrap removes the module directory argument from `sys.argv`, inserts it in `sys.path`, and calls the launch function.
- **D3. Module directory resolved once.** A process keeps the set it started with when `current` is switched.
- **D4. `launch` in the dispatcher.** It sets `sys.argv[0]` to the invocation path and imports `shared.runtime_paths`, whose directories are computed at import, before `llmctl` rewrites `sys.argv`.
- **D5. Provisioning.** `uv python install --no-bin` with `UV_PYTHON_INSTALL_DIR=<root>/python`, then `uv sync --frozen --no-dev --no-install-project` with `UV_LINK_MODE=copy`, so that the venv shares no file with the user cache and holds no first-party source path. The check compares installed distributions with `uv export --frozen --no-dev --no-emit-project`.
- Persisted schema check: does not apply.

## Implementation steps
1. **Phase 1: Dispatcher and stub**
   - [ ] Add the launch function and its tests (`REQ-004`; `scripts/entrypoints/dispatch.py`, `tests/entrypoints/test_entrypoints_dispatch.py`).
   - [ ] Create the stub, its build script, and their tests (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-006`; `deploy/launcher_stub.c`, `deploy/build_launcher_stub.sh`, `tests/deploy/test_launcher_stub.py`).
2. **Phase 2: Provisioning**
   - [ ] Create the provisioning script and its tests (`REQ-005`; `deploy/provision_runtime_venv.sh`, `tests/deploy/test_provision_runtime_venv.py`).
3. **Phase 3: Verification**
   - [ ] Provision a temporary root outside `/opt/llm`, link the staged modules, and run `llmctl --check-imports` and one MCP server through the stub (`REQ-001`, `REQ-005`).
   - [ ] Run the validation gates, the full test suite, and diff-cover (`REQ-001` to `REQ-006`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| stub and build script | Integration | `uv run pytest tests/deploy/test_launcher_stub.py -q` | All pass | new files |
| provisioning script | Unit (stubbed `uv`) | `uv run pytest tests/deploy/test_provision_runtime_venv.py -q` | All pass | new files |
| dispatcher | Unit | `uv run pytest tests/entrypoints -q` | All pass | passes at the evidence revision |
| real runtime | Manual | provision a temporary root, then `<root>/bin/llmctl --check-imports` | exit 0 | not run: nothing to run yet |
| whole repository | Gates and suite | `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` | Pass | passed for commit 2c452914b's parent |

## Risks
- **Risk**: The runtime interpreter's minor version differs from the build interpreter and the modules do not load. -> **Mitigation**: both follow `.python-version`, and provisioning fails on a mismatch.
- **Risk**: A replaced `venv` or module directory is writable by another user. -> **Mitigation**: provisioning removes group and world write permission, and a test checks it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the launch function, the stub, and its build script | Completed | — | 20261226-173338 |  |
| 2 | Create the provisioning script | Completed | — | 20261226-173338 |  |
| 3 | Verify on this host and run the gates | Completed | 20261226-173410 | 20261226-173410 | temporary root: llmctl --check-imports exit 0, mcp_file_read answered /health (401), Pss 70 MB, no onefile extraction; gates, full suite, diff-cover pass; independent verification: 2 findings (reused venv contents, writable install root) fixed; <root>/python is still reused as installed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-171852_01_scripts_entrypoints_dispatch.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-171852_02_tests_entrypoints_test_entrypoints_dispatch.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-171852_03_deploy_launcher_stub.c.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-171852_04_deploy_build_launcher_stub.sh.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-171852_05_tests_deploy_test_launcher_stub.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-171852_06_deploy_provision_runtime_venv.sh.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-171852_07_tests_deploy_test_provision_runtime_venv.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-134901_binmod002_launcher-stub-runtime-venv.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-171713
- **Evidence revision**: 2c452914b62a0deb9e1816c7b7eac1d7bdba4f64
- **Related target files**: `deploy/launcher_stub.c`, `deploy/build_launcher_stub.sh`, `deploy/provision_runtime_venv.sh`, `scripts/entrypoints/dispatch.py`, `tests/deploy/test_launcher_stub.py`, `tests/deploy/test_provision_runtime_venv.py`, `tests/entrypoints/test_entrypoints_dispatch.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent (launcher stub) | `deploy/launcher_stub.c` | 1 | AC-1, AC-2, AC-3 | `tests/deploy/test_launcher_stub.py` | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria (missing path message) | `deploy/launcher_stub.c` | 1 | AC-1, AC-2, AC-3 | `tests/deploy/test_launcher_stub.py` | Explicit in issue |
| REQ-003 | Issue Implementation Intent (isolation) | `deploy/launcher_stub.c` | 1 | AC-1, AC-2, AC-3 | `tests/deploy/test_launcher_stub.py` | Explicit in issue |
| REQ-006 | Issue Required Changes (build step) | `deploy/build_launcher_stub.sh` | 1 | AC-6 | `tests/deploy/test_launcher_stub.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (provisioning); user decision 2026-12-26 | `deploy/provision_runtime_venv.sh` | 2 | AC-5 | `tests/deploy/test_provision_runtime_venv.py` | Explicit in issue |
| REQ-004 | Issue Required Changes; `scripts/shared/runtime_paths.py` | `scripts/entrypoints/dispatch.py` | 1 | AC-4 | `tests/entrypoints/test_entrypoints_dispatch.py` | Confirmed by repository evidence |
| REQ-001 | Issue Implementation Intent (launcher stub) | `tests/deploy/test_launcher_stub.py` | 1 | AC-1, AC-2, AC-3, AC-6 | `tests/deploy/test_launcher_stub.py` | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria (missing path message) | `tests/deploy/test_launcher_stub.py` | 1 | AC-1, AC-2, AC-3, AC-6 | `tests/deploy/test_launcher_stub.py` | Explicit in issue |
| REQ-003 | Issue Implementation Intent (isolation) | `tests/deploy/test_launcher_stub.py` | 1 | AC-1, AC-2, AC-3, AC-6 | `tests/deploy/test_launcher_stub.py` | Explicit in issue |
| REQ-006 | Issue Required Changes (build step) | `tests/deploy/test_launcher_stub.py` | 1 | AC-1, AC-2, AC-3, AC-6 | `tests/deploy/test_launcher_stub.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (provisioning); user decision 2026-12-26 | `tests/deploy/test_provision_runtime_venv.py` | 2 | AC-5 | `tests/deploy/test_provision_runtime_venv.py` | Explicit in issue |
| REQ-004 | Issue Required Changes; `scripts/shared/runtime_paths.py` | `tests/entrypoints/test_entrypoints_dispatch.py` | 1 | AC-4 | `tests/entrypoints/test_entrypoints_dispatch.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-171852 -->
