## Goal

Carry out the frozen row 92 change on `tests/agent/commands/test_agent_cmd_context.py` (Modify): Remove the patched `agent.memory.count_ops` targets and the memory status line.

## Scope
**Release unit**: single atomic cutover

Phase 7 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 92): Modify. Requirement: REQ-004 (pin, manual CRUD and the retired configuration keys); REQ-008 (runtime call sites that still depend on the legacy path); REQ-009 (test consistency with amem001's classification). Acceptance criterion: AC-04, AC-08, AC-09.

## Assumptions

- Verified at the current source: Step 3 consumer scan: `:18` imports `_format_memory_status` and `:572-575`, `:724-725` patch the removed `agent.memory.count_ops` functions.
- Corrected this cycle: `:14-16` does not reproduce; `:18` imports `_format_memory_status` and the patched `agent.memory.count_ops` targets are `:572-575`, `:724-725`.
- Verified at HEAD: the patch targets are inside cases whose subject is gone — `:572-575` belongs to `TestFormatMemoryStatus` (`:558-578`), which tests the function row 64 removed, and `:724-725` belongs to `test_collect_context_state_with_memory` (`:711-728`), which asserts `result.mem_status`, the field row 64 removed. Both cases have no producer, so the whole `TestFormatMemoryStatus` class and that case are removed rather than rewritten, and the import keeps only `_build_budget`. The `_make_ctx` fixture line `ctx.services_required.memory = None` (`:46`) named the slot row 58 removed and has no consumer at HEAD, so it is dropped with them. The remaining memory references in the file are the retained `_memory_injected` history-marker cases and the "In-memory conversation history" wording, which are not the retired service.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/agent/commands/test_agent_cmd_context.py`

### Procedure
- Remove the patched `agent.memory.count_ops` targets and the memory status line.
- Apply the change at `tests/agent/commands/test_agent_cmd_context.py:18`, `tests/agent/commands/test_agent_cmd_context.py:572-575`, `tests/agent/commands/test_agent_cmd_context.py:724-725`.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: `:18` imports `_format_memory_status` and `:572-575`, `:724-725` patch the removed `agent.memory.count_ops` functions.
- Related Tests (frozen row 92): `tests/agent/commands/test_agent_cmd_context.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/commands/test_agent_cmd_context.py -q`.
- `uv run pytest tests/agent/commands`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/agent/commands/test_agent_cmd_context.py` contains no reference to the retired names this row is responsible for, and AC-04, AC-08, AC-09 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The `/db rebuild-fts` command, which stays registered.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-164616 | 20261205-164616 |  import at :18 keeps only _build_budget. The two patched count_ops targets belong to cases with no producer after row 64: TestFormatMemoryStatus (:558-578, the function itself is gone) and test_collect_context_state_with_memory (:711-728, which asserted result.mem_status), so both are removed; the _make_ctx fixture line :46 named the slot row 58 removed and is dropped. Retained: the _memory_injected history-marker cases and the In-memory conversation wording |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-164616 | 20261205-164616 |  no separate companion test - this file is its own companion (frozen row 92) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-164616 | 20261205-164616 | tests/agent/commands/test_agent_cmd_context.py 70 passed (2 cases removed). tests/agent/commands is now green except the amem009 documentation-table case in test_command_def_sync.py. Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-164616 | 20261205-164616 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-004 (pin, manual CRUD and the retired configuration keys); REQ-008 (runtime call sites that still depend on the legacy path); REQ-009 (test consistency with amem001's classification)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/agent/commands/test_agent_cmd_context.py`
