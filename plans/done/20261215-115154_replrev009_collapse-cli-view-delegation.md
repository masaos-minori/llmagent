## Goal
- Give the REPL writer surface one interface owner, `OutputPort` (Option A), by deleting the unused `WriterBase` ABC and the ten `CLIView` forwarding methods that have no production caller, and make the command registry share the view's single port instance, without changing any printed output or any lifecycle.

## Priority
Medium

## Scope
- **In-Scope**: delete `WriterBase` and ten dead forwarders in `scripts/agent/cli_view.py`; pass `self._view.port` to `CommandRegistry` in `scripts/agent/startup_component_init.py`; repoint and prune `tests/test_cli_view.py`; add the shared-port test; update `agent_07_02`; regenerate the manifest and `agent_13`.
- **Out-of-Scope**: the eight forwarders production still calls (`write_token`, `write_progress` and the six notice methods), the spinner's direct `print` calls (documented as a terminal-control bypass), the library-side default ports (`tool_output.py`, `export_formatter.py`, `workflow/validate.py`, `commands/mixin_base.py` class default), the unused `write_progress`/`clear_progress` port methods, `ExportOutputPort`, terminal-UI behavior, and the `write_success`/`write_no_data` body duplication.
- **Dependencies**: N/A: no hard dependency. Sequencing-only (Issue Dependencies): land after the pass-through initializer Plan and the dispatch-lookup Plan so `CommandRegistry.__init__` is settled; related to the output-port method deduplication Plan, either order with a rebase.

## Background
`scripts/agent/cli_view.py` defines `WriterBase` (eleven `NotImplementedError` stubs) and `CLIView(WriterBase)`, which forwards to an internally built `CliOutputPort`; `OutputPort` in `scripts/agent/commands/output_port.py` is the structural protocol that already contains the whole surface. `ComponentInitializer._init_command_registry` builds `CommandRegistry(self._ctx)`, which creates its own `CliOutputPort`.

## Problem
Verification against the tree confirmed the duplication and corrected the Issue in six places. (1) Option A is clearly the right choice: `WriterBase` has no production use (`rg` finds only its definition, the `CLIView` base, `agent_07_02:47`, the manifest, and `agent_13:44`, and in tests only `tests/test_cli_view.py:16,421-486`). (2) `OutputPort` is already `@runtime_checkable` (`output_port.py:13`), so the Issue's open question is answered and protocol-based `isinstance` assertions work. (3) The Issue's wiring is wrong in two details: `AgentREPL.__init__` builds `CLIView(list(self.SLASH_COMMANDS))` at `repl.py:80` with no port of its own and there is no `self._out`, and `port` is a property, not a method; the simplest correct wiring builds no new port at all: `CommandRegistry(self._ctx, self._view.port)`. (4) Not every forwarder can go: `agent_07_02:37` and the factory wiring inject `view.write_token`, `write_compress_notice`, `write_turn_start`, `write_turn_end`, and `write_llm_error` as callbacks, and `write_warning` (21 production calls), `write_fatal` (10), `write_turn_not_persisted`, and `write_startup_banner` are called through the view; deleting them would repoint about forty production sites and the mock-view assertions in about seventy test lines for no gain. The ten forwarders with zero production callers are `write`, `write_table`, `write_error`, `write_success`, `write_no_data`, `write_validation_error`, `write_kv`, `write_file`, `write_stderr`, and `clear_progress`; those are deleted, following the Issue's own rule that a wrapper goes when its last consumer is gone. (5) `write_progress` and `clear_progress` have no production caller on either the view or the port (`rg` outside the two files), which is dead code outside this Issue's scope and is recorded for a separate Issue. (6) Deleting `WriterBase` removes three tests that assert only the ABC's own contract (`test_partial_writer_satisfies_writer_base`, `test_full_writer_satisfies_writer_base`, `test_partial_writer_raises_on_unimplemented_method`) and the nine delegation tests of deleted forwarders; the Issue's "no reduction in the 54 tests" cannot hold for tests of deleted code, and the replacement and kept tests are listed explicitly.

## Reason for Change
The writer surface should be defined once; today a new output method needs a protocol entry, an ABC stub, a port implementation, and a view wrapper, and the registry and the view write through two separate port instances.

## Implementation Intent
Option A. Delete `WriterBase` and the ten dead forwarders; keep `CLIView` as the terminal-management class (readline, history, spinner, spinner-aware token and progress writes) plus the eight production-called forwarders; document that spinner frames and the clear sequence are terminal control and bypass the port; construct the registry with `self._view.port`.

## Requirements
- `REQ-001`: `WriterBase` is deleted, `CLIView` is a plain class, the unused `ABC` import is removed, and no reference to `WriterBase` remains in `scripts`, `tests`, `docs`, or `registry`.
- `REQ-002`: The ten `CLIView` forwarders with no production caller are deleted; the eight production-called forwarders, `write_token`, `write_progress`, `port`, readline and spinner methods are unchanged.
- `REQ-003`: `ComponentInitializer._init_command_registry` constructs `CommandRegistry(self._ctx, self._view.port)` so the view and the registry share one `CliOutputPort`; the lifecycle ownership (readline setup, history save) is unchanged.
- `REQ-004`: `tests/test_cli_view.py` keeps every test of retained behavior, replaces the `WriterBase` inheritance assertion with `isinstance(view.port, OutputPort)`, repoints `test_clear_progress` to `view.port.clear_progress()`, and deletes only tests of deleted code; a new test asserts `cmds._out is view.port`.
- `REQ-005`: All printed output is byte-identical; the spinner's direct writes are documented in the `CLIView` docstring as terminal control that bypasses the port.
- `REQ-006`: `agent_07_02` names the surviving design (one `OutputPort`, a shared instance, the retained forwarders and the callback wiring) and the manifest and `agent_13` are regenerated without `WriterBase`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/test_cli_view.py` | Modify | Replace ABC tests, repoint the clear-progress test, delete tests of deleted forwarders | REQ-004; AC-3, AC-4 | `tests/test_cli_view.py:16,146,238-290,418-490` (checked in Step 2) | itself | Verified |
| `scripts/agent/cli_view.py` | Modify | Delete `WriterBase` and the ten dead forwarders; document the spinner bypass | REQ-001, REQ-002, REQ-005; AC-1, AC-2 | `scripts/agent/cli_view.py:24-69,211-247` (checked in Step 2) | `tests/test_cli_view.py` | Verified |
| `tests/agent/test_startup_component_init.py` | Modify | Add the shared-port test | REQ-003, REQ-004; AC-5 | `tests/agent/test_startup_component_init.py:28,126-144` (checked in Step 2) | itself | Verified |
| `scripts/agent/startup_component_init.py` | Modify | Pass the view's port to the registry | REQ-003; AC-5 | `scripts/agent/startup_component_init.py:106-112` (checked in Step 2) | `tests/agent/test_startup_component_init.py` | Verified |
| `docs/23_agent/agent_07_02_cli-and-commands-cliview.md` | Modify | Replace the Test Protocols line and describe the shared port | REQ-006; AC-6 | `docs/23_agent/agent_07_02_cli-and-commands-cliview.md:37,47` (checked in Step 2) | N/A: documentation | Verified |
| `registry/manifests/agent_api.yaml` | Modify | Regenerate with the manifest generator | REQ-006; AC-6 | `registry/manifests/agent_api.yaml:44-45` (checked in Step 2) | N/A: generated file | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Regenerate the guarded block | REQ-006; AC-6 | `docs/23_agent/agent_13_reference-api-generated.md:44` (checked in Step 2) | N/A: generated file | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/commands/output_port.py` | `OutputPort` (runtime-checkable) and `CliOutputPort`; not edited | REQ-001 |
| `scripts/agent/commands/registry.py` | `CommandRegistry.__init__(ctx, out)` accepts the port and keeps its default for tests | REQ-003 |
| `scripts/agent/repl.py` | Builds `CLIView` at `:80` with no port; unchanged | REQ-003 |
| `scripts/agent/factory.py` | Injects `view.write_token`, `view.write_compress_notice` as callbacks (`:85-146`) | REQ-002 |
| `tests/test_output_port.py` | Covers the port methods whose view forwarders are deleted; unchanged | REQ-004 |
| `scripts/agent/resource_shutdown_coordinator.py` | Calls `write_history` at shutdown; lifecycle unchanged | REQ-003 |

## Acceptance Criteria
- AC-1: `rg -n "WriterBase" scripts tests docs registry` returns no match (REQ-001).
- AC-2: `rg -n "def (write|write_table|write_error|write_success|write_no_data|write_validation_error|write_kv|write_file|write_stderr|clear_progress)\(" scripts/agent/cli_view.py` returns no match, and the eight retained forwarders, `write_token`, and `write_progress` remain (REQ-002).
- AC-3: `uv run pytest tests/test_cli_view.py tests/test_output_port.py -q` passes; only tests of deleted code are removed, listed in the Plan Tests section (REQ-004).
- AC-4: `uv run pytest tests/agent/test_repl.py tests/agent/test_repl_error_handling.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_agent_factory.py tests/agent/test_startup_component_init.py -q` passes unchanged except the added test (REQ-002).
- AC-5: the new test asserts `cmds._out is view.port` after `_init_command_registry` (REQ-003).
- AC-6: after `uv run python tools/generate_reference_table.py --manifests`, `WriterBase` is gone from the manifest and `agent_13`, `--check` reports no drift, and `agent_07_02` no longer names `WriterBase` (REQ-006).
- AC-7: `uv run ruff check scripts tests`, `uv run mypy --no-namespace-packages scripts/agent/cli_view.py scripts/agent/startup_component_init.py`, and `PYTHONPATH=scripts uv run lint-imports` pass (REQ-005).

## Tests
- Delete `test_partial_writer_satisfies_writer_base`, `test_full_writer_satisfies_writer_base`, `test_partial_writer_raises_on_unimplemented_method` and the `PartialWriter` and `FullWriter` doubles: they assert only the deleted ABC (REQ-004).
- Replace `test_cliview_inherits_writerbase` with an assertion that `view.port` satisfies the runtime-checkable `OutputPort` (the view itself no longer implements the whole protocol, so the assertion moves to its port) (REQ-004).
- Repoint `test_clear_progress` to `view.port.clear_progress()` and delete the nine delegation tests of `clear_progress`, `write_table`, `write_kv`, `write_stderr`, `write_error`, `write_success`, `write_no_data`, `write_validation_error`, and `write_file` (REQ-004).
- Add the shared-port test in `tests/agent/test_startup_component_init.py` (REQ-003).
- Run the REPL, startup, and factory suites unchanged (REQ-002).

## Documentation Impact
Required (REQ-006): `agent_07_02` line 47 (the `WriterBase` bullet) is replaced by the single-owner statement and line 37's callback description stays; the generated manifest and `agent_13` are regenerated, never hand-edited. Located through `docs/00_index.md` task-scope mapping; edits follow `skills/python-documentation/SKILL.md` and the doc gates of `rules/tool-gates.md`; docs stay in English.

## Assumptions
- Option A is chosen by this Plan as the Issue's recommended default; the maintainer's open question is answered by the evidence in Problem.
- The eight production-called forwarders stay because they are injected callbacks or called about forty times through the view; their removal is a separate, larger repointing that this Plan does not take on.
- Deleting the ten forwarders changes no production behavior: `rg` over `scripts` finds no `view.<name>` call for them, and `CLIView` is never passed where an `OutputPort` is expected (`rg` for `out=`, `output=`, `port=` with a view finds none).
- `CLIView` ceases to satisfy the full `OutputPort` protocol; no code relies on that.
- Overlap with the pass-through initializer, dispatch-lookup, output-port deduplication, and other Plans touching the command layer is sequencing only.
- Overlap on `registry/manifests/agent_api.yaml` and the generated reference with the exception-trim and vocabulary-deletion Plans was judged compatible in Step 8b: each removes different rows; land one at a time and regenerate once per commit.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the unused `write_progress` and `clear_progress` port methods should be removed | No production caller exists; removal is outside this Issue | Record for a separate Issue; the Plan leaves them | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/test_cli_view.py` | Modify | Low | 1 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/cli_view.py` | Modify | High | 1 | High (97% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_component_init.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/startup_component_init.py` | Modify | High | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_07_02_cli-and-commands-cliview.md` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | 45 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low | 32 | High (100% single author) | not applicable (rsynced) |

## Design
Path B (seven targets across `scripts/`, `tests/`, `docs/`, and `registry/`).

Architecture: no new import edge; `cli_view.py` drops the `abc` import and keeps its edge to `agent.commands.output_port`; the shared instance flows from `CLIView.port` to `CommandRegistry`'s existing `out` parameter, so no constructor signature changes; `PYTHONPATH=scripts uv run lint-imports` stays at 10 kept, 0 broken. Dependency graph: `rg -n "WriterBase|(_view|view)\.(write|clear)" scripts tests` gives the per-method production caller counts above. Consumer scan (deleting public methods of `CLIView`): every candidate caller is a test row; no production caller exists.

Predictable fallout check: generated blocks - `WriterBase` leaves the manifest and `agent_13`; pinned counts and module size (`cli_view.py` shrinks); skill size and tool inventory are not affected.

Historical analysis (`fill_affected_areas.py`) supplies churn and bus factor; operational dependency inspection: none.

Validation quality baseline (HEAD `655b82704`): `tests/test_cli_view.py` has 54 tests and `tests/test_output_port.py` 41; the delegation tests of the ten deleted forwarders are the only removed behavior tests. diff-cover: the changed production lines are deletions and one argument; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Tests first**
   - [ ] Add the shared-port test (fails until Phase 2) (REQ-003, REQ-004; `tests/agent/test_startup_component_init.py`)
   - [ ] Repoint `test_clear_progress` and replace the ABC inheritance assertion while the old code still exists (REQ-004; `tests/test_cli_view.py`)
2. **Phase 2: Wiring**
   - [ ] Construct the registry with the view's port (REQ-003; `scripts/agent/startup_component_init.py`)
3. **Phase 3: Deletion**
   - [ ] Delete the ABC tests and doubles and the nine delegation tests (REQ-004; `tests/test_cli_view.py`)
   - [ ] Delete `WriterBase` and the ten forwarders; document the spinner bypass (REQ-001, REQ-002, REQ-005; `scripts/agent/cli_view.py`)
4. **Phase 4: Documentation and generated files**
   - [ ] Update `agent_07_02` (REQ-006; `docs/23_agent/agent_07_02_cli-and-commands-cliview.md`)
   - [ ] Run `uv run python tools/generate_reference_table.py --manifests` and `--check` (REQ-006; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`)
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run the validation plan; the changes are rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/test_cli_view.py`, `tests/test_output_port.py` | Unit | `uv run pytest tests/test_cli_view.py tests/test_output_port.py -q` | Pass; only tests of deleted code removed |
| `tests/agent/` | Integration of startup and REPL | `uv run pytest tests/agent/test_repl.py tests/agent/test_repl_error_handling.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_agent_factory.py tests/agent/test_startup_component_init.py -q` | Pass |
| `scripts/`, `tests/` | Static and contract | `uv run ruff check scripts tests`; `uv run mypy --no-namespace-packages scripts/agent/cli_view.py scripts/agent/startup_component_init.py`; `PYTHONPATH=scripts uv run lint-imports` | Clean; 10 kept, 0 broken |
| manifest and reference | Generator | `uv run python tools/generate_reference_table.py --manifests`; `--check` | `WriterBase` removed; no drift |
| `docs/` | Doc gates | `uv run python tools/run_validation_gates.py` | Pass |
| `scripts/agent/` | Suite and coverage | `uv run pytest tests/agent`; `rules/toolchain.md` section 7 sequence | Pass; at or above 90% |

## Risks
- **Risk**: a production caller of a deleted forwarder exists in a path `rg` misses (for example through `getattr`) → **Mitigation**: the full agent suite runs and the caller scan covers `view`, `_view`, and callback references.
- **Risk**: passing the view's port to the registry changes output ordering → **Mitigation**: both wrote to stdout through separate stateless `CliOutputPort` objects, so there is no buffered state; the shared-port test and the REPL suites cover output.
- **Risk**: tests that build `ComponentInitializer` with a `MagicMock` view receive a mock port → **Mitigation**: the registry does not call the port at construction; run the startup suites to confirm.
- **Risk**: concurrent Plans editing `cli_view.py` or the command layer → **Mitigation**: land one at a time, after the settled Plans named in Dependencies.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: tests first (rows 1, 3) | Completed | — | 20261215-183915 |  |
| 2 | Phase 2: wiring (row 4) | Completed | — | 20261215-183915 |  |
| 3 | Phase 3: deletion (rows 1-2) | Completed | — | 20261215-183915 |  |
| 4 | Phase 4: documentation and generated files (rows 5-7) | Completed | — | 20261215-183915 |  |
| 5 | Phase 5: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-121126_02_scripts_agent_cli_view.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-121126_04_scripts_agent_startup_component_init.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-121126_05_docs_23_agent_agent_07_02_cli-and-commands-cliview.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261215-121126_06_registry_manifests_agent_api.yaml.md | 4 | Procedure | Completed | — | — |
| implementations/20261215-121126_07_docs_23_agent_agent_13_reference-api-generated.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-102127_replrev009_collapse-cli-view-delegation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-115154
- **Evidence revision**: 655b8270437508799f4c3d4de5b6ca05b32c9cfb
- **Related target files**: `tests/test_cli_view.py`, `scripts/agent/cli_view.py`, `tests/agent/test_startup_component_init.py`, `scripts/agent/startup_component_init.py`, `docs/23_agent/agent_07_02_cli-and-commands-cliview.md`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-004 | Issue Testing Expectations; Step 2 listed the affected nodes | `tests/test_cli_view.py` | 1, 3 | AC-3, AC-4 | `tests/test_cli_view.py` | Confirmed by repository evidence |
| REQ-001 | Issue Option A; Step 2 found no production use | `scripts/agent/cli_view.py` | 3 | AC-1, AC-2 | `tests/test_cli_view.py` | Confirmed by repository evidence |
| REQ-002 | Issue Implementation Intent (delete a wrapper with its last consumer); Step 2 caller counts | `scripts/agent/cli_view.py` | 3 | AC-1, AC-2 | `tests/test_cli_view.py` | Confirmed by repository evidence |
| REQ-005 | Issue Constraints and Implementation Intent (document the bypass) | `scripts/agent/cli_view.py` | 3 | AC-1, AC-2 | `tests/test_cli_view.py` | Explicit in issue |
| REQ-003 | Issue Required Changes; Step 2 corrected the wiring | `tests/agent/test_startup_component_init.py` | 1 | AC-5 | `tests/agent/test_startup_component_init.py` | Confirmed by repository evidence |
| REQ-004 | Issue Testing Expectations; Step 2 listed the affected nodes | `tests/agent/test_startup_component_init.py` | 1 | AC-5 | `tests/agent/test_startup_component_init.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes; Step 2 corrected the wiring | `scripts/agent/startup_component_init.py` | 2 | AC-5 | `tests/agent/test_startup_component_init.py` | Confirmed by repository evidence |
| REQ-006 | Issue Documentation Impact | `docs/23_agent/agent_07_02_cli-and-commands-cliview.md` | 4 | AC-6 | N/A | Confirmed by repository evidence |
| REQ-006 | Issue Documentation Impact | `registry/manifests/agent_api.yaml` | 4 | AC-6 | N/A | Confirmed by repository evidence |
| REQ-006 | Issue Documentation Impact | `docs/23_agent/agent_13_reference-api-generated.md` | 4 | AC-6 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-121126 -->
