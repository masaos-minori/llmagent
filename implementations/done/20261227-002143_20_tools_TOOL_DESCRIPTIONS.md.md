## Goal
Describe the module build as the deployed form in the tool rows (REQ-004, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `manage_binaries.py` row and the path-form sentence naming the deploy scripts.

## Assumptions
- The `generate_nuitka_helpers_header.py` row names `deploy/build_binaries.sh` only as its caller (a build-host toolchain fact, not a production-layout statement); it retires with the one-file toolchain in the Phase 4 follow-up decision, so its wording stays reviewable under AC-4.

- The owner instruction adopts the Plan Design's recommended route (task-level approval): Path B with one procedure per target row; Phases 1-3 execute now and Phase 4 stays gated on the user's recorded host measurements and confirmation (UNK-01/UNK-02). Phase 4 rows carry their full procedure, but their Execution Status rows stay Pending with the gating note.
- Program names stay hard links to the launcher stub, so service scripts need no new launch commands (Plan Assumption; binmod002 verification ran `llmctl` and `mcp_file_read` through the stub).
- `deploy/dev_ctl.sh` and `deploy/init_db.sh` need no change (Plan Assumptions and Reference Files).
- The Phase 4 program-name source is `scripts/entrypoints/programs.py`: `PROGRAM_NAMES = ("llmctl",) + tuple(PROGRAMS)`, because the `llmctl` dispatcher is not an entry of `PROGRAMS` while its bin name is still a program name.
- The staged set is what `deploy/build_modules.sh` and `deploy/build_launcher_stub.sh` write into `MODULES_STAGE_DIR` (default `${XDG_CACHE_HOME:-$HOME/.cache}/llmagent-modules/stage`): one `<pkg>.<abi>.so` per first-party package with its `<pkg>.<abi>.so.build-info.json` and `.stamp`, the package data directories, and the `llmagent-stub` launcher with its own build info.
- Phase 3 documents describe the module layout as the production layout while the onefile scripts remain in the repository, no longer read by the deploy path (Plan Risk mitigation: the first swap saves the files `bin` held into `bin.onefile/`).
- The module-layout toolchain already exists and passes its tests (binmod001-003, `tests/tools/test_module_set.py`); this Plan switches what production runs to it.

## Design decisions
- The `manage_binaries.py` row leads with the module set: staged check (`check --modules --stage-dir`), install-and-switch swap, rollback, and revision record; the legacy one-file forms are named as serving the retained one-file scripts until Phase 4.

- D1: `deploy/deploy.sh` takes its root from `LLMAGENT_ROOT` (default `/opt/llm`), as `deploy/provision_runtime_venv.sh` does; every deployment path derives from that root.
- D2 order: check the stage, copy configuration, provision the runtime venv, swap the set, record the revision; a failed step leaves the deployed set unchanged because the check runs before any write and the swap itself refuses before touching anything.
- D3: `rollback --modules` does not restore the runtime venv; after a `uv.lock` change a rollback also means provisioning from the older revision, and the documents say so.
- D4: program names move from the onefile source table to `scripts/entrypoints/programs.py` in Phase 4 (row `tools/_module_set.py`, companion rows).
- Staged-check design (REQ-001): a new `tools/_module_set.py::check_staged(stage, rev, repo)` reuses `verify` (completeness and file form), `_missing_data` (package data), and `_check_member` (build info, checksum, dirty tree, source-path staleness against `rev`); it returns `name -> (status, detail)` over the packages and the stub. Program-name and installed-set checks do not apply to a stage.
- Staged-check CLI (REQ-001): `manage_binaries.py check --modules --stage-dir DIR [--rev auto] [--strict] [--list-stale]`; with `--modules`, exactly one of `--root` (installed current set) or `--stage-dir` (staged set) is required and neither given is a usage error (exit `2`). `deploy/deploy.sh` keeps the `DEPLOY_STRICT_BINARIES` knob (`0` makes stale/unknown a warning) on the staged check.
- Canonical rebuild hint (pinned by the service-script test rows): rebuild with `deploy/build_modules.sh` (naming the affected package where applicable) and `deploy/build_launcher_stub.sh`, then deploy with `deploy/deploy.sh`. Canonical rollback hint: `python3 tools/manage_binaries.py rollback --modules --root /opt/llm`.
- `tests/deploy/test_deploy_module_layout.py` runs a copy of the real `deploy/deploy.sh` inside a synthetic repository root under `tmp_path` (`deploy.sh` derives `REPO_ROOT` from its own location), with a fake provision script and a PATH shim `uv`; the only new knob the script needs is `LLMAGENT_ROOT` (D1).

## Alternatives considered
- Keeping the onefile layout as the deployed form (rejected: the measured 263 MB per-process tmpfs extraction exhausts the host's 1.9 GB tmpfs before all configured MCP servers run).
- Splitting the cutover across two deploys (rejected: `swap --modules` saves the files `bin` held before the first swap, so one commit is revertible on the host via `rollback --modules`).
- Making Phase 4 unconditional with Phases 1-3 (rejected: the Plan gates it on the user's recorded measurements and confirmation).

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Rewrite the `manage_binaries.py` row: staged-set completeness, checksum, and freshness check before deploy (`check --modules --stage-dir`), installed-set freshness (`check --modules --root`), install-and-switch swap and rollback with the saved pre-cutover files, and the revision record; keep the per-package freshness, one-rename switch, and hard-linked program names wording.
2. Keep the path-form sentence (`python3 "${REPO_ROOT}/tools/manage_binaries.py"` used by `deploy/deploy.sh` and `deploy/start_agent.sh`) accurate: drop `deploy/build_binaries.sh` from the naming list once row 04 removes its call, listing the module-build scripts that call the tool (`deploy/build_modules.sh`, `deploy/build_launcher_stub.sh`).

### Method
- Row edits in the table's style.

### Details
- The row stays one physical line (table constraint).

## Compatibility considerations
- Only the consumers named in the Procedure are affected; program names, launch commands, configuration files, and `config/agent.toml` do not change.

## Security considerations
- The row changes no trust boundary: the module-layout checks in `tools/_module_set.py` (ELF form, stub executability, no group- or world-writable entries under the install root, program names hard-linked to the current stub) stay enforced.

## Rollback considerations
- Repository side: revert this commit. Production side: `python3 tools/manage_binaries.py rollback --modules --root /opt/llm` restores the previous module set, or the files `bin` held before the first swap (`bin.onefile/`); it does not restore the runtime venv (Design D3), so after a `uv.lock` change a rollback also means provisioning from the older revision.

## Validation plan
- `check_tool_descriptions` coverage of the changed row via the gate sequence; AC-4 rg review.

## Completion criteria
- The tool reference describes the module layout as what deploy runs; no row states production runs one-file binaries.

## Out of Scope
- Rows of other tools; the helpers-header tool's retirement (Phase 4 follow-up).

- Running a deployment or the measurements themselves: the user deploys after Phase 3, records memory and tmpfs figures, and gates Phase 4 (UNK-01); no file on an existing host (`bin.prev`, `bin.onefile`, `/opt/llm/scripts`) is removed by this Plan (UNK-02).
- First-party behavior, `CommandValidator`, `config/agent.toml`, and database migration (Plan Out-of-Scope).
- `deploy/nuitka_ccache_wrapper.sh` and `tools/generate_nuitka_helpers_header.py`: they belong to the onefile toolchain and retire with it only after Phase 4; retiring that toolchain is a follow-up decision, not a row of this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the manage_binaries row and the path-form sentence | Completed | 2026-12-27 | 2026-12-27 | Phase 3 |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-27 | 2026-12-27 | covered by the gate sequence |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-27 | 2026-12-27 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-27 | 2026-12-27 | this document is the doc row |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261226-134903_binmod004_retire-onefile-binaries.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-175642_binmod004_retire-onefile-binaries.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261227-002143
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
