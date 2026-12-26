## Goal
Describe the module layout as the production layout: build order, runtime layout, failure behavior, and rollback (REQ-004, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: section 2.6 and the sentences elsewhere in the file that state the one-file layout.

## Assumptions
- The host-side facts are the implemented binmod001-003 behavior (`tools/_module_set.py` docstring is the reference); the document describes what `deploy.sh` now does after row 04.

- The owner instruction adopts the Plan Design's recommended route (task-level approval): Path B with one procedure per target row; Phases 1-3 execute now and Phase 4 stays gated on the user's recorded host measurements and confirmation (UNK-01/UNK-02). Phase 4 rows carry their full procedure, but their Execution Status rows stay Pending with the gating note.
- Program names stay hard links to the launcher stub, so service scripts need no new launch commands (Plan Assumption; binmod002 verification ran `llmctl` and `mcp_file_read` through the stub).
- `deploy/dev_ctl.sh` and `deploy/init_db.sh` need no change (Plan Assumptions and Reference Files).
- The Phase 4 program-name source is `scripts/entrypoints/programs.py`: `PROGRAM_NAMES = ("llmctl",) + tuple(PROGRAMS)`, because the `llmctl` dispatcher is not an entry of `PROGRAMS` while its bin name is still a program name.
- The staged set is what `deploy/build_modules.sh` and `deploy/build_launcher_stub.sh` write into `MODULES_STAGE_DIR` (default `${XDG_CACHE_HOME:-$HOME/.cache}/llmagent-modules/stage`): one `<pkg>.<abi>.so` per first-party package with its `<pkg>.<abi>.so.build-info.json` and `.stamp`, the package data directories, and the `llmagent-stub` launcher with its own build info.
- Phase 3 documents describe the module layout as the production layout while the onefile scripts remain in the repository, no longer read by the deploy path (Plan Risk mitigation: the first swap saves the files `bin` held into `bin.onefile/`).
- The module-layout toolchain already exists and passes its tests (binmod001-003, `tests/tools/test_module_set.py`); this Plan switches what production runs to it.

## Design decisions
- Section 2.6 title becomes `### 2.6 Compiled Artifacts (NUITKA `--module` sets)`; every statement that production runs `--onefile` binaries is replaced (AC-4).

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
`docs/90_deployment/deployment_01_deployment.md`

### Procedure
1. Rewrite the section 2.6 opening: production runs compiled package modules (`<pkg>.<abi>.so` built with Nuitka `--module`) executed by the runtime venv through the launcher stub; program names in `/opt/llm/bin/` are hard links to the current set's stub; `deploy/build_modules.sh`, `deploy/build_launcher_stub.sh`, and `deploy/deploy.sh` are the build and deploy commands, and `deploy/deploy.sh` provisions the runtime venv (`deploy/provision_runtime_venv.sh`) as part of the deploy.
2. Rewrite the deployed-host layout list: `/opt/llm/modules/<id>/` sets with `current`/`previous` links switched by one rename, `/opt/llm/bin/` program names (ownership/writability confinement sentence kept), `/opt/llm/bin.onefile/` holding the files `bin` held before the first module swap, `/opt/llm/python/` and `/opt/llm/venv/` as the provisioned runtime, and the unchanged dict/config/registry/docs bullets.
3. Rewrite the `llmctl` and `eventbus` bullets as program names dispatched through the stub (`llmctl <module>` unchanged; `LLMCTL_BIN=deploy/dev_ctl.sh` stays for development), and the pre-flight paragraph to name `deploy/deploy.sh` and the module set instead of the removed script names.
4. Rewrite the Build, freshness, and rollback paragraph: the staged set is checked (`tools/manage_binaries.py check --modules --stage-dir`) for completeness, checksums, and freshness before anything is written; `swap --modules` installs the content-hashed set and switches `current`; `rollback --modules` restores the previous set or the `bin.onefile/` files; state Design D3 — a rollback does not restore the runtime venv, so after a `uv.lock` change it also means provisioning from the older revision; `DEPLOYED_REV` records the deployed commit and the module set id with its per-member source commits; `DEPLOY_STRICT_BINARIES` keeps its meaning.
5. Rewrite the Build and deploy order paragraph: first deployment `build_sqlite_vec.sh`, `build_modules.sh`, `build_launcher_stub.sh`, `deploy.sh`, `init_db.sh`, `setup_services.sh`, `start_agent.sh`; update is `check --modules --root /opt/llm` reporting stale members, rebuilding the named packages plus the stub, `deploy.sh`, then restarting the affected processes; drop the `patchelf` sentence (one-file specific).
6. Update the "Which components run from binaries" table rows (after a code change: rebuild the package module, redeploy, restart) and the section 2.5 sentence about launching `/opt/llm/bin/agent` so it cites the module layout instead of `deploy/build_binaries.sh`.

### Method
- In-place section rewrite; keep the `Explicit in code` attribution style and English (docs language rule).

### Details
- AC-4 review: the file names `deploy/build_modules.sh`, `deploy/build_launcher_stub.sh`, and `tools/manage_binaries.py` commands; no statement claims production runs `--onefile` binaries. The `bin.onefile/` bullet names it only as the saved pre-cutover files.

## Compatibility considerations
- Only the consumers named in the Procedure are affected; program names, launch commands, configuration files, and `config/agent.toml` do not change.

## Security considerations
- The row changes no trust boundary: the module-layout checks in `tools/_module_set.py` (ELF form, stub executability, no group- or world-writable entries under the install root, program names hard-linked to the current stub) stay enforced.

## Rollback considerations
- Repository side: revert this commit. Production side: `python3 tools/manage_binaries.py rollback --modules --root /opt/llm` restores the previous module set, or the files `bin` held before the first swap (`bin.onefile/`); it does not restore the runtime venv (Design D3), so after a `uv.lock` change a rollback also means provisioning from the older revision.

## Validation plan
- `rg -n -i "onefile|build_binaries|build_llmctl|build_eventbus" docs rules skills --glob '*.md'` shows no production-layout statement (AC-4); `check_docs_consistency.py --domain deployment`; the gate sequence.

## Completion criteria
- Section 2.6 and every related sentence describe the module layout with build order, failure behavior, and rollback including the venv caveat.

## Out of Scope
- File trees and port numbers (skills/DESIGN.md constraint); the one-file scripts themselves (Phase 4).

- Running a deployment or the measurements themselves: the user deploys after Phase 3, records memory and tmpfs figures, and gates Phase 4 (UNK-01); no file on an existing host (`bin.prev`, `bin.onefile`, `/opt/llm/scripts`) is removed by this Plan (UNK-02).
- First-party behavior, `CommandValidator`, `config/agent.toml`, and database migration (Plan Out-of-Scope).
- `deploy/nuitka_ccache_wrapper.sh` and `tools/generate_nuitka_helpers_header.py`: they belong to the onefile toolchain and retire with it only after Phase 4; retiring that toolchain is a follow-up decision, not a row of this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite section 2.6 and the related sentences | Completed | 2026-12-27 | 2026-12-27 | Phase 3 |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-27 | 2026-12-27 | covered by row 05 and the AC-4 rg |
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
- **Related target files**: `docs/90_deployment/deployment_01_deployment.md`
