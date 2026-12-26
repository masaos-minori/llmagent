## Goal
- Place, check, switch, and roll back the module build as one artifact set, as the onefile binaries are handled today.
- Production is unchanged until the cutover (binmod004).

## Priority
Medium

## Scope
- **In-Scope**: a module-set layout under the install root; its freshness check, atomic switch, rollback, pruning, and revision record; the stub's build info.
- **Out-of-Scope**: `deploy/deploy.sh` and the service scripts (binmod004 calls the new forms); anything under `/opt/llm`; the onefile handling.
- **Dependencies**: binmod001 and binmod002 are implemented. binmod004 depends on this Plan.

## Background
- `tools/manage_binaries.py` handles the onefile set and is run by path with the system `python3` (`Explicit in code`).
- A running process keeps its mapped files; rewriting one in place can crash it (`Operationally observed` 2026-12-26).
- The stub resolves `<root>/modules/current` once at start (binmod002).

## Problem
The module build has no placement, freshness check, or rollback.

## Reason for Change
Without them the module layout cannot be deployed with the guarantees of the onefile layout.

## Implementation Intent
- One directory per build, named by the content of its files, selected by the `current` symlink.
- The runtime venv is provisioned separately from the set; a `uv.lock` change marks every package stale.

## Requirements
- `REQ-001`: Freshness is judged per package: the module of package `<pkg>` is stale when `scripts/<pkg>/`, `pyproject.toml`, or `uv.lock` changed since its recorded commit, or was built dirty; the stub when its source or build script changed; a missing module, a checksum mismatch, or a non-ELF file fails the check.
- `REQ-002`: `swap --modules` verifies the staged set (one module per first-party package and the stub, each matching its build info), installs it as `<root>/modules/<content id>` without writing into an existing set, switches `<root>/modules/current` by one rename, keeps the replaced set as `previous`, hard-links the program names in `<root>/bin` to the set's stub, removes other sets, and on a failure leaves the previous state.
- `REQ-003`: `rollback --modules` restores the previous set in one step; after the first module swap it restores the files that `bin` held before it, which the swap saved in `<root>/bin.onefile`.
- `REQ-004`: `record-revision` records the current module set's id and each package's source commit, the onefile subcommands behave as before, and the tool still runs by path with the standard library.
- `REQ-005`: `deploy/build_launcher_stub.sh` writes the stub's build info with `manage_binaries.py write-info`.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B
**Implementation route**: procedure - six target rows (Path B)
**Verification class**: independent - the tool deletes installed sets and places the files that strict command confinement trusts

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_module_set.py` | Create the module-set layout: verify, place, switch, prune, roll back, and check. | The module build has no placement, freshness, or rollback. | REQ-001, REQ-002, REQ-003 / AC-1, AC-2, AC-3 | `tools/manage_binaries.py` swaps one file at a time and has no directory switch | `tests/tools/test_module_set.py` | Verified |
| `tools/manage_binaries.py` | Add the `--modules` form of `check`, `swap`, and `rollback`, and record the module set in `record-revision`. | The deploy scripts call one tool. | REQ-004 / AC-4 | `_build_parser` requires `--bin-dir` or `--stage-dir` per subcommand | `tests/tools/test_module_set.py` | Verified |
| `tests/tools/test_module_set.py` | Create tests of the module set through the command line. | Pins REQ-001 to REQ-005. | REQ-001, REQ-002, REQ-003, REQ-004 / AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_manage_binaries.py` uses temporary repositories | itself | Verified |
| `deploy/build_launcher_stub.sh` | Record the stub's build info. | The stub needs a freshness record like the modules. | REQ-005 / AC-5 | `deploy/build_modules.sh` calls `write-info`; the stub script does not | `tests/deploy/test_launcher_stub.py` | Verified |
| `tests/deploy/test_launcher_stub.py` | Add a test of the recorded build info. | Pins REQ-005. | REQ-005 / AC-5 | The module fixture builds the stub with the script | itself | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Describe the module-set behavior and the new private module. | The tool reference lists every tool. | REQ-004 / AC-4 | `manage_binaries.py` row names binaries only | `tests/tools/test_module_set.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `deploy/build_modules.sh` | Staging layout: modules, build info, data directories. | `tools/_module_set.py` |
| `deploy/launcher_stub.c` | The layout the stub expects. | `tools/_module_set.py` |
| `tests/tools/test_manage_binaries.py` | Onefile behavior that stays; unchanged. | `tools/manage_binaries.py` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A change under one `scripts/<pkg>/` reports only that package as stale.
- `AC-2` (`REQ-002`): `swap --modules` installs a complete set or nothing, and the previous set's files are byte-identical afterwards; program names are hard links to the current stub.
- `AC-3` (`REQ-003`): `rollback --modules` restores the previous set, or the saved onefile files after the first swap.
- `AC-4` (`REQ-004`): `DEPLOYED_REV` lists the set id and per-package commits; the existing tests of the tool pass unchanged.
- `AC-5` (`REQ-005`): The build script leaves `llmagent-stub.build-info.json`.

## Tests
- `tests/tools/test_module_set.py` drives `manage_binaries.main` on temporary repositories and roots.
- `tests/deploy/test_launcher_stub.py` checks the build info.
- New tests are in a new module rather than in `tests/tools/test_manage_binaries.py`.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` only; deployment documents change in binmod004.

## Assumptions
- Resolved from the Issue: `<root>/modules/<id>` with a `current` and a `previous` symlink; the venv is not versioned with the set.
- flowfix003 is implemented; the onefile table now holds `llmctl` and `eventbus`.
- The overlap on `tools/TOOL_DESCRIPTIONS.md` with other Frozen Plans is compatible: they edit the rows of other tools.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Behavior of a process that started two swaps ago and imports lazily. | An observation on the host. | A package is one extension module loaded whole; binmod004 restarts services on each deploy. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_module_set.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `tools/manage_binaries.py` | Modify | Low | 3 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_module_set.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not deployed) |
| `deploy/build_launcher_stub.sh` | Modify | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `tests/deploy/test_launcher_stub.py` | Modify | Low | 1 | High (100% single author) | not applicable (not deployed) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 148 | High (100% single author) | not applicable (not rsynced) |

## Design
- **D1. Set id** is a hash of the staged names and checksums: an identical build installs nothing new.
- **D2. Switch order**: install the set, switch `current`, then relink the program names; a failure restores `current`, the links, and `previous`.
- **D3. Program names** are `agent`, `eventbus`, `llmctl`, and the MCP names of `BINARY_SOURCES`.
- **D4. First swap** (no `current`): the existing `bin` files are copied to `<root>/bin.onefile` once.
- **D5. Module code in `tools/_module_set.py`** keeps `manage_binaries.py` within the size gate.
- Persisted schema check: does not apply.

## Implementation steps
1. **Phase 1: Module set**
   - [ ] Create the layout module and wire the command line (`REQ-001` to `REQ-004`; `tools/_module_set.py`, `tools/manage_binaries.py`, `tests/tools/test_module_set.py`).
2. **Phase 2: Stub info and reference**
   - [ ] Add the build info call and its test (`REQ-005`; `deploy/build_launcher_stub.sh`, `tests/deploy/test_launcher_stub.py`).
   - [ ] Add the module form to the tool reference (`REQ-004`; `tools/TOOL_DESCRIPTIONS.md`).
3. **Phase 3: Verification**
   - [ ] Swap and roll back the staged real build in a temporary root outside `/opt/llm` and run `llmctl` through it (`REQ-002`, `REQ-003`).
   - [ ] Run the validation gates and the full test suite (`REQ-001` to `REQ-005`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| module set | Unit | `uv run pytest tests/tools/test_module_set.py tests/tools/test_manage_binaries.py -q` | All pass | existing tests pass at the evidence revision |
| stub build | Integration | `uv run pytest tests/deploy/test_launcher_stub.py -q` | All pass | passes at the evidence revision |
| real build | Manual | `swap --modules` into a temporary root, run `llmctl`, `rollback --modules` | exit 0 | not run: nothing to run yet |
| whole repository | Gates and suite | `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` | Pass | passed before the evidence revision |

## Risks
- **Risk**: A swap or a prune removes files in use. -> **Mitigation**: no existing set is written into; only sets other than `current` and `previous` are removed.
- **Risk**: A failed swap leaves program names on the wrong stub. -> **Mitigation**: restore `current` and the links; a test injects the failure.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module set handling | Completed | — | 20261226-175454 |  |
| 2 | Record the stub info and update the reference | Completed | — | 20261226-175454 |  |
| 3 | Verify on this host and run the gates | Completed | 20261226 | 20261226 | Real build swapped into a temporary root; llmctl passed. Independent verification found 11 issues, all fixed with tests: links switch by one rename, rollback to saved files is re-runnable, leftover temp links are unlinked, data manifest, permission and symlink checks, lock. Full suite Pass. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-173647_01_tools__module_set.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-173647_02_tools_manage_binaries.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-173647_03_tests_tools_test_module_set.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-173647_04_deploy_build_launcher_stub.sh.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-173647_05_tests_deploy_test_launcher_stub.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-173647_06_tools_TOOL_DESCRIPTIONS.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-134902_binmod003_manage-module-artifacts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-173542
- **Evidence revision**: a478039f9433c8aecb1ab8e6672ba246d63ca398
- **Related target files**: `tools/_module_set.py`, `tools/manage_binaries.py`, `tests/tools/test_module_set.py`, `deploy/build_launcher_stub.sh`, `tests/deploy/test_launcher_stub.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent (freshness per package) | `tools/_module_set.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_module_set.py` | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria (complete set or nothing) | `tools/_module_set.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_module_set.py` | Explicit in issue |
| REQ-003 | Issue Acceptance Criteria (rollback); binmod004 keeps the last onefile set | `tools/_module_set.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_module_set.py` | Explicit in issue |
| REQ-004 | Issue Required Changes and Constraints | `tools/manage_binaries.py` | 1 | AC-4 | `tests/tools/test_module_set.py` | Explicit in issue |
| REQ-001 | Issue Implementation Intent (freshness per package) | `tests/tools/test_module_set.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_module_set.py` | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria (complete set or nothing) | `tests/tools/test_module_set.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_module_set.py` | Explicit in issue |
| REQ-003 | Issue Acceptance Criteria (rollback); binmod004 keeps the last onefile set | `tests/tools/test_module_set.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_module_set.py` | Explicit in issue |
| REQ-004 | Issue Required Changes and Constraints | `tests/tools/test_module_set.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_module_set.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (the stub is checked like the modules) | `deploy/build_launcher_stub.sh` | 2 | AC-5 | `tests/deploy/test_launcher_stub.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (the stub is checked like the modules) | `tests/deploy/test_launcher_stub.py` | 2 | AC-5 | `tests/deploy/test_launcher_stub.py` | Explicit in issue |
| REQ-004 | Issue Required Changes and Constraints | `tools/TOOL_DESCRIPTIONS.md` | 2 | AC-4 | `tests/tools/test_module_set.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-173647 -->
