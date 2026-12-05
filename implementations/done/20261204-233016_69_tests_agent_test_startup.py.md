## Goal

Carry out the frozen row 69 change on `tests/agent/test_startup.py` (Modify): Remove the pinned-notes injection regression that asserts the retired memory block.

## Scope
**Release unit**: single atomic cutover

Phase 6 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 69): Modify. Requirement: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-009 (test consistency with amem001's classification); REQ-010 (startup and shutdown without a JSONL directory). Acceptance criterion: AC-03, AC-09, AC-10.

## Assumptions

- Verified at the current source: Step 3 consumer scan: `:67-78` assert that the pinned-notes block is not injected.
- Corrected this cycle: `:64-67` does not reproduce; the pinned-notes regression is `:67-78`.
- Verified at HEAD: `:67-78` is `TestStartupOrchestratorSetupPrompt::test_no_pinned_notes_block_injected`, so the frozen claim holds. The class also holds three cases that read the retired memory block (`test_memory_snippets_are_injected_when_enabled` `:82-101`, `test_no_memory_injection_when_disabled` `:104-117`, `test_memory_snippets_truncated_when_exceeds_limit` `:135-154`); their producer was removed by row 61, so they are removed here per the standing caller decision for unplanned consumers and recorded as a plan gap. `test_history_set_to_system_message` is kept, with its now-dead `ctx.services_required.memory = None` fixture line removed.
- Gap recorded: `TestStartupMemoryFailures` (`:636`) has no memory case at HEAD — the three cases it holds cover `_report_readiness()`; its docstring named the classifier row 61 removed and is corrected here, while the class name is left unchanged.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/agent/test_startup.py`

### Procedure
- Remove the pinned-notes injection regression that asserts the retired memory block.
- Apply the change at `tests/agent/test_startup.py:67-78`.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: `:67-78` assert that the pinned-notes block is not injected.
- Related Tests (frozen row 69): `tests/agent/test_startup.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_prompt_setup.py tests/agent/test_startup_severity_classification.py tests/agent/test_agent_repl_tool_exec.py tests/agent/test_agent_factory.py tests/agent/test_context.py tests/agent/test_conversation_state_manager.py`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/agent/test_startup.py` contains no reference to the retired names this row is responsible for, and AC-03, AC-09, AC-10 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The retained `snippet_filter` call sites and the budget attribution in `scripts/agent/llm_turn_runner.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-153025 | 20261205-153025 |  test_no_pinned_notes_block_injected (:67-78) removed; the 3 cases that read the retired memory block (:82-101, :104-117, :135-154) lost their producer with row 61 and are removed here per the standing caller decision; test_history_set_to_system_message kept with its dead memory fixture line removed; TestStartupMemoryFailures docstring corrected (the class covers _report_readiness at HEAD) |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-153025 | 20261205-153025 |  tests/agent/test_startup.py 33 passed; the red state carried from member 61/62 is resolved by this cycle |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-153025 | 20261205-153025 | doc validation set 181 passed, 1 skipped. Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-153025 | 20261205-153025 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-009 (test consistency with amem001's classification); REQ-010 (startup and shutdown without a JSONL directory)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/agent/test_startup.py`
