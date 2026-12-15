## Goal
- Give the two `_logical_call_id` operations distinct names without creating an import cycle, by renaming the uuid7 generator in `scripts/agent/tool_preparation.py` to `_new_logical_call_id`, and correct the four documents that point at a module that no longer defines the accessor.

## Priority
Low

## Scope
- **In-Scope**: rename the generator and its two uses plus the one test import; correct the four stale documentation references.
- **Out-of-Scope**: the accessor `tool_call_identity._logical_call_id` and its four `tool_runner.py` call sites, the uuid7 fallback body, the empty-id sentinel, `_canonical_args_hash` and the args-hash consolidation, replay-directive matching, the transport AC-3 gate, and any move of the generator into `tool_call_identity.py`.
- **Dependencies**: Sequencing-only: the args-hash consolidation Plan edits `scripts/agent/tool_preparation.py`; land this rename first so the hash change does not move around it. No blocking dependency.

## Background
Two private functions are named `_logical_call_id`: a zero-argument uuid7 generator (`scripts/agent/tool_preparation.py:152-169`, used at `:146` and `:185`) and a one-argument accessor (`scripts/agent/tool_call_identity.py:17-25`, used by `scripts/agent/tool_runner.py` at `:115,230,409,418`). `tests/agent/test_tool_preparation.py:462-465` imports the generator.

## Problem
One concept uses one name for two incompatible operations, and the documents point at a stale home. Verification against the tree found corrections to the Issue: (1) the Issue's preferred option, moving the generator into `tool_call_identity.py`, creates a module cycle: `scripts/agent/tool_call_identity.py:13` already imports `agent.tool_preparation.PreparedToolCall` and `tool_preparation` would then import `tool_call_identity`; the Issue's own instruction is to prefer the option without a cycle, so this Plan takes its alternative (rename the generator in place); (2) the stale documentation references are four, not one: `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md:43`, `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md:81`, `docs/22_mcp/mcp_03_03_transport-and-health.md:39`, and `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:146-147` all name `tool_runner` as the owner, while `mcp_06_06:66` already names `tool_call_identity._logical_call_id()` correctly.

## Reason for Change
Removes the misleading same-name pair and the wrong module pointers in the contract chapters, with the smallest edit that adds no cycle.

## Implementation Intent
Rename only the generator (`_new_logical_call_id`), leaving the accessor name so `tool_runner.py` stays untouched. State in the docs that the id is generated in `tool_preparation._new_logical_call_id` and read by `tool_call_identity._logical_call_id`. The uuid7 body, the `getattr(uuid, "uuid7", None)` seam, and the empty-string sentinel stay byte-identical.

## Requirements
- `REQ-001`: Rename the generator to `_new_logical_call_id` in `scripts/agent/tool_preparation.py` (definition and the two uses at `:146` and `:185`) with the body unchanged.
- `REQ-002`: Point the uuid7 fallback test at `_new_logical_call_id` with its version-7 and RFC-4122 assertions unchanged.
- `REQ-003`: Correct the four stale documentation references so each names the module that defines the function: generation in `tool_preparation._new_logical_call_id`, reading in `tool_call_identity._logical_call_id`.
- `REQ-004`: No behavior change: the generated value is a version-7 RFC-4122 uuid string, the accessor still returns `""` without an execution context, and no import cycle is introduced between `tool_preparation` and `tool_call_identity`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_preparation.py` | Modify | Rename the generator and its two uses | REQ-001, REQ-004; AC-1, AC-4 | `scripts/agent/tool_preparation.py:152` defines the generator; `:146` and `:185` call it; the module has no manifest entry for it (checked in Step 3) | `tests/agent/test_tool_preparation.py`, `tests/agent/test_audit_log_format.py` | Verified |
| `tests/agent/test_tool_preparation.py` | Modify | Import and call `_new_logical_call_id` in the fallback test | REQ-002; AC-2 | `tests/agent/test_tool_preparation.py:462,465` import and call the generator (checked in Step 3) | itself | Verified |
| `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | Modify | Replace `tool_runner._logical_call_id` with the real generator | REQ-003; AC-3 | `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md:43` names `tool_runner._logical_call_id`; `rg` finds no `def` there (checked in Step 2) | N/A: documentation | Verified |
| `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` | Modify | Replace the `scripts/agent/tool_runner.py::_logical_call_id` reader pointer | REQ-003; AC-3 | `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md:81` (checked in Step 2) | N/A: documentation | Verified |
| `docs/22_mcp/mcp_03_03_transport-and-health.md` | Modify | Replace the `scripts/agent/tool_runner.py::_logical_call_id` pointer | REQ-003; AC-3 | `docs/22_mcp/mcp_03_03_transport-and-health.md:39` (checked in Step 2) | N/A: documentation | Verified |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Modify | Replace the `scripts/agent/tool_runner.py` `_logical_call_id` pointer | REQ-003; AC-3 | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:146-147` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/tool_call_identity.py` | Defines the accessor that keeps its name and imports `PreparedToolCall` from `tool_preparation`, which is why the generator must not move there | REQ-004 |
| `scripts/agent/tool_runner.py` | Calls the accessor at four sites that stay unchanged | REQ-004 |
| `scripts/shared/http_transport.py` | Its AC-3 gate refuses an empty call id, the sentinel the accessor keeps (`:288-302`) | REQ-004 |
| `tests/agent/test_audit_log_format.py` | Pins that the audit record carries the uuid7 logical call id | REQ-004 |

## Acceptance Criteria
- AC-1: `rg -n "def _logical_call_id" scripts` returns exactly one match (the accessor in `tool_call_identity.py`) and `rg -n "def _new_logical_call_id" scripts` returns exactly one match in `tool_preparation.py` (REQ-001).
- AC-2: `uv run pytest tests/agent/test_tool_preparation.py -k "uuid7 or fallback"` passes with the version-7 and `RFC_4122` assertions unchanged (REQ-002).
- AC-3: `rg -n "tool_runner\._logical_call_id|tool_runner\.py::_logical_call_id|tool_runner\.py` " docs` shows no remaining pointer that names `tool_runner` as the owner of the logical call id (REQ-003).
- AC-4: `uv run pytest tests/agent/test_tool_preparation.py tests/agent/test_tool_audit.py tests/agent/test_audit_log_format.py` then `uv run pytest tests/agent` pass; `uv run mypy scripts/agent` and `uv run ruff check scripts/agent` are clean; `PYTHONPATH=scripts uv run lint-imports` stays at 10 kept / 0 broken (REQ-004).
- AC-5: the doc gates of `rules/tool-gates.md` pass for the four edited chapters (`uv run python tools/run_validation_gates.py`) and `uv run python tools/generate_reference_table.py --check` shows no drift (REQ-003).

## Tests
- `tests/agent/test_tool_preparation.py`: the fallback test (monkeypatched absent `uuid.uuid7`) keeps asserting `parsed.version == 7` and `parsed.variant == uuid.RFC_4122` against the renamed function (REQ-001, REQ-002).
- `tests/agent/test_tool_audit.py` and `tests/agent/test_audit_log_format.py` run unchanged and prove the audit record still carries the id (REQ-004).
- Cycle proof: `python -c "import agent.tool_preparation, agent.tool_call_identity"` succeeds with `PYTHONPATH=scripts` and the import blocks of the two modules are unchanged (REQ-004).

## Documentation Impact
Required: four documentation files carry code claims about the owner of the logical call id (REQ-003): the end-to-end tracing chapter (`docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`), the tool execution chapter (`docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`), the transport chapter (`docs/22_mcp/mcp_03_03_transport-and-health.md`), and the dedup chapter (`docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`), all located through `docs/00_index.md` task-scope mapping. Each edit follows `skills/python-documentation/SKILL.md` and the doc gates of `rules/tool-gates.md`; docs stay in English.

## Assumptions
- The generator stays in `tool_preparation.py` because it is the single construction site of `ToolExecutionContext` (`new_execution_context`) and moving it would create a cycle with `tool_call_identity.py`.
- No manifest or generated table names either helper (`rg -n "_logical_call_id|tool_call_identity" registry docs/23_agent/*generated*` finds no entry), so no regeneration is required.
- The args-hash Plan edits other functions of `scripts/agent/tool_preparation.py`; this Plan's hunks (`:146`, `:152`, `:185`) are disjoint, so the overlap is compatible and the rename lands first.
- Overlap with the single canonical args hash Plan on `scripts/agent/tool_preparation.py` and `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` was judged compatible in Step 8b: that Plan edits `_canonical_args_hash` and the `args_hash` join paragraph, this Plan edits the generator and the call-id pointer; the hunks are disjoint and this Plan lands first.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the ADR-018 split intended `tool_call_identity.py` to own generation as well as reading | The module docstring's wording and the code placement disagree and no ADR text was found that settles it | Plan keeps generation in preparation to avoid the cycle; the maintainer can reopen as a separate move Issue | False |
| UNK-02 | Whether an empty accessor value has a defined meaning at the dedup key at `tool_runner.py:230` | Not traced; this Plan does not change the value | Out of scope: the sentinel is preserved byte-for-byte | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_preparation.py` | Modify | Medium | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_preparation.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_03_transport-and-health.md` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: six modification targets (one source file, one test, four documents).

Architecture: `PYTHONPATH=scripts uv run lint-imports` reports 10 kept, 0 broken at HEAD `ba0a25ccc`. The import direction `tool_call_identity -> tool_preparation` already exists (`tool_call_identity.py:13`); moving the generator would reverse it, so the rename-in-place option avoids a cycle.

Dependency graph: `rg -n "_logical_call_id" scripts tests docs registry` lists the generator (two uses), the accessor (four `tool_runner.py` sites), one test import, and the four stale documentation pointers; every one is a target row, a reference row, or unchanged by design.

Consumer scan (rename of a private symbol): all candidates covered above; no manifest or generated table references the name.

Predictable fallout check: module size - `tool_preparation.py` 14018 B and `tool_call_identity.py` 1571 B, far under 32768 B; skill size, pinned counts, tool inventory: not affected; generated blocks: none reference the helpers; docs gates apply to the four edited chapters.

Historical analysis (`fill_affected_areas.py`) supplies churn and bus factor; operational dependency inspection: no port, database, lock, or dependency change, so `ss` and `pip-audit` do not apply.

Validation quality baseline (HEAD `ba0a25ccc`, 2026-12-15): `radon cc -s` `_logical_call_id` (generator) A (2); `vulture --min-confidence 80` exit 0 with the target scanned; `bandit -c pyproject.toml` no issues. diff-cover: changed `scripts/` lines are a rename covered by the preparation and audit tests; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Rename the generator**
   - [ ] Rename the generator and its two uses, and update the fallback test import and call in the same step (REQ-001, REQ-002, REQ-004; `scripts/agent/tool_preparation.py`, `tests/agent/test_tool_preparation.py`)
2. **Phase 2: Correct the documentation pointers**
   - [ ] Update the four chapters to name `tool_preparation._new_logical_call_id` for generation and `tool_call_identity._logical_call_id` for reading, then run the doc gates (REQ-003; `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`, `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`, `docs/22_mcp/mcp_03_03_transport-and-health.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`)
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the validation plan; the source change is rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-004; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/tool_preparation.py` | Unit | `uv run pytest tests/agent/test_tool_preparation.py tests/agent/test_tool_audit.py tests/agent/test_audit_log_format.py` | Pass with the renamed generator |
| `scripts/agent/` | Static and contract | `uv run mypy scripts/agent`; `uv run ruff check scripts/agent tests/agent`; `PYTHONPATH=scripts uv run lint-imports` | Clean; 10 kept, 0 broken |
| `docs/` | Doc gates | `uv run python tools/run_validation_gates.py` | All applicable doc checkers pass |
| `scripts/agent/` | Suite and coverage | `uv run pytest tests/agent`; `rules/toolchain.md` section 7 sequence | Pass; at or above 90% |

## Risks
- **Risk**: a stale pointer survives in a document this review did not grep → **Mitigation**: AC-3's `rg` over `docs` and the doc gates; the Step 2 search covered `docs`, `scripts`, `tests`, and `registry`.
- **Risk**: the rename misses a call site and fails at runtime → **Mitigation**: `rg -n "_logical_call_id()" scripts tests` returns no zero-argument call after the change, and the preparation tests exercise both uses.
- **Risk**: the doc edits break a docs content or consistency check → **Mitigation**: run `tools/run_validation_gates.py` after editing and keep wording to a module-name substitution.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: rename the generator and its test import (rows 1-2) | Completed | 20261215-193239 | 20261215-193239 | executed 2026-12-15 via procedure 01; generator and two uses renamed, fallback test re-pointed, 129 passed |
| 2 | Phase 2: correct four documentation pointers (rows 3-6) | Completed | 20261215-193239 | 20261215-193239 | executed 2026-12-15 via procedures 03-06; the four stale pointers now name generation in tool_preparation._new_logical_call_id and reading in tool_call_identity._logical_call_id; docs gates Pass with the three pre-existing source_missing false positives recorded |
| 3 | Phase 3: verification and deployment hand-off (no target row) | Completed | 20261215-193239 | 20261215-193239 | rsynced; deploy is the user's decision. Verified in the same single full run as mcprev005 (no scripts/ change beyond the rename, diff-cover 100%) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-101723_01_scripts_agent_tool_preparation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-101723_03_docs_22_mcp_mcp_06_06_end-to-end-tool-call-tracing.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-101723_04_docs_23_agent_agent_06_01_tool-execution-and-approval-execution.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-101723_05_docs_22_mcp_mcp_03_03_transport-and-health.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-101723_06_docs_41_db_db_09_mcp_dedup_and_execution_snapshot.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-141006_mcprev006_own-logical-call-id.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-095828
- **Evidence revision**: ba0a25ccc213df3d83b6a88eb6862cbd8de5703d
- **Related target files**: `scripts/agent/tool_preparation.py`, `tests/agent/test_tool_preparation.py`, `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`, `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`, `docs/22_mcp/mcp_03_03_transport-and-health.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent (alternative); `tool_preparation.py:146,152,185` | `scripts/agent/tool_preparation.py` | 1 | AC-1, AC-4 | `tests/agent/test_tool_preparation.py`, `tests/agent/test_audit_log_format.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints | `scripts/agent/tool_preparation.py` | 1 | AC-1, AC-4 | `tests/agent/test_tool_preparation.py`, `tests/agent/test_audit_log_format.py` | Explicit in issue |
| REQ-002 | Issue Required Changes; `tests/agent/test_tool_preparation.py:457-469` | `tests/agent/test_tool_preparation.py` | 1 | AC-2 | `tests/agent/test_tool_preparation.py` | Confirmed by repository evidence |
| REQ-003 | Issue Documentation Impact; Step 2 found four stale references, not one | `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | 2 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-003 | Issue Documentation Impact; Step 2 found four stale references, not one | `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` | 2 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-003 | Issue Documentation Impact; Step 2 found four stale references, not one | `docs/22_mcp/mcp_03_03_transport-and-health.md` | 2 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-003 | Issue Documentation Impact; Step 2 found four stale references, not one | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 2 | AC-3 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-101723 -->
