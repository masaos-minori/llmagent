## Goal
- Make an interrupted or degraded-store replay of `edit_file` impossible by declaring `edit_file` non-retryable, so the dedup gate fails closed for it and never re-runs an already applied edit.

## Priority
High

## Scope
- **In-Scope**: change the declared `retry_policy` of `edit_file`; keep the `RETRYABLE_TOOLS` reference set equal to the declarations; add regression tests for the degraded path and the declaration; add one documentation sentence that states the replay-safety criterion for a retryable declaration.
- **Out-of-Scope**: dedup key, TTL and healthy-path acquisition semantics; a content-hash precondition on the `edit_file` API; other tools' classification (`move_file`, `rag_delete_document` stay as declared).
- **Dependencies**: N/A: none (no open sibling issue or plan touches these files).

## Background
- The ADR-004 exception "Retryable fail-open (overlay-only `store_error`)" was approved on 2026-12-06 and rests on the premise that a retryable tool is replayable without an unreplayable duplicate.
- Retryability is decided by each tool's declared `retry_policy` (`retry_policy_is_retryable`, `dispatch._retryable`, `tool_call_identity._classify_retry_class`); `RETRYABLE_TOOLS` is reference data pinned equal to the declarations by a drift test.
- `_apply_text_edits` replaces the first occurrence of `old_text`; a replay is rejected when `new_text` does not contain `old_text` but is applied again when it does (anchor-preserving insertion).
- The same classification also enables healthy-store interrupted-row recovery (`allow_interrupted_recovery=retryable` in `dedup_gate.py`), so the risk is not limited to the degraded path.

## Problem
`edit_file` is declared `same_logical_call_only`, so a degraded dedup store lets it proceed with `store_error`, and an expired-lease row is replayed; a replayed anchor-preserving edit is applied twice. The declared `idempotency_required: True` does not hold for it.

## Reason for Change
A replay silently corrupts file content in a failure window, and the ADR rationale is false for one tool of the approved set. Correcting the declaration restores the ADR premise without changing the approved decision text.

## Implementation Intent
Use the single retry authority (the declaration): mark `edit_file` non-retryable (`never`, the value `mdq_tools.py` already uses together with `idempotency_required: True`). Dispatch then fails closed with `dedup_store_error` in the degraded path and refuses interrupted-row replay, and the Agent classifies it `non_retryable`. No dispatcher change is needed. Rejected alternative: a degraded-path-only exclusion in `dispatch.py`, which would create a second authority and leave the healthy-path replay.

## Requirements
- `REQ-001`: `edit_file` declares a non-retryable `retry_policy`, and `RETRYABLE_TOOLS` no longer contains it.
- `REQ-002`: With the dedup store failing, a non-dry `edit_file` call is refused with `dedup_store_error` and its handler does not run; the other six retryable tools keep their behavior.
- `REQ-003`: A regression test pins the declaration and the refusal so a later change of `edit_file` to a retryable policy fails a test.
- `REQ-004`: The dedup documentation states that a tool may declare a retryable policy only when re-running the same call has no additional effect or is rejected.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/file/write_tools.py` | Modify the `edit_file` entry's `retry_policy` from `same_logical_call_only` to `never`. | The declaration is the retry authority and the current value enables replay. | `REQ-001`, `AC-1` | `edit_file` entry declares `"retry_policy": "same_logical_call_only"` with `idempotency_required: True`; `mdq_tools.py` pairs `never` with `idempotency_required: True` (checked in Step 3) | `tests/shared/test_tool_constants.py`, `tests/mcp_servers/test_mcp_dispatch.py` | Verified |
| `scripts/shared/tool_constants.py` | Modify `RETRYABLE_TOOLS` to drop `edit_file`. | The reference set must equal the declarations (`test_retryable_reference_equals_declared_retryable`). | `REQ-001`, `AC-1` | `RETRYABLE_TOOLS` lists `edit_file` among seven names; drift test asserts equality with declarations (checked in Step 3) | `tests/shared/test_tool_constants.py` | Verified |
| `tests/shared/test_tool_constants.py` | Modify by adding a test that `edit_file` is declared non-retryable and is outside `RETRYABLE_TOOLS`. | Pins the declaration like `test_mdq_write_tools_are_explicitly_non_retryable`. | `REQ-003`, `AC-3` | `TestRetryClassDriftConsistency` already has explicit non-retryable tests for `trigger_workflow` and mdq write tools (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/test_mcp_dispatch.py` | Modify by adding a store-failure test driven by the real `edit_file` declaration. | Proves the degraded path refuses `edit_file` while the handler does not run. | `REQ-002`, `AC-2` | `test_store_error_retryable_proceeds_non_retryable_fails_closed` shows the fixture pattern (`durable`, `_boom`, `_tool_retry_policies`) (checked in Step 3) | itself | Verified |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Modify by adding the replay-safety criterion sentence beside the retry-class mapping. | Documents why a declaration must be replay-safe. | `REQ-004`, `AC-4` | The retry-class mapping paragraph names `same_logical_call_only` and `reconcile_then_retry` as the replayable class and does not state a criterion (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/dispatch.py` | `_retryable`, `_degraded_decision`, `_acquire_dedup` consume the declaration unchanged. | `REQ-002` |
| `scripts/mcp_servers/dedup_gate.py` | `allow_interrupted_recovery=retryable` shows the healthy-path effect. | `REQ-001` |
| `scripts/shared/tool_metadata.py` | `RETRY_POLICY_RETRYABLE_VALUES` and `retry_policy_is_retryable`. | `REQ-001` |
| `scripts/agent/tool_call_identity.py` | Agent-side `_classify_retry_class` uses the same declaration. | `REQ-001` |
| `scripts/mcp_servers/file/write_service.py` | `_apply_text_edits` first-occurrence replace is the non-idempotent case. | `REQ-003` |
| `scripts/mcp_servers/mdq/mdq_tools.py` | Precedent for `never` with `idempotency_required: True`. | `REQ-001` |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | The approved exception text stays valid once the declaration is corrected (no decision change). | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `uv run python -c` reading the `write_tools.TOOL_LIST` shows `edit_file` with a policy for which `retry_policy_is_retryable` is False, and `"edit_file" not in RETRYABLE_TOOLS`; `tests/shared/test_tool_constants.py` passes.
- `AC-2` (`REQ-002`): with `try_acquire_execution` raising, dispatching `edit_file` returns `is_error` with `error_type == "dedup_store_error"` and the handler call count is 0.
- `AC-3` (`REQ-003`): the new declaration test fails when `edit_file` is set back to `same_logical_call_only`.
- `AC-4` (`REQ-004`): the documentation sentence exists and `uv run python tools/run_validation_gates.py` passes.

## Tests
- `REQ-001`/`REQ-003`: a test in `tests/shared/test_tool_constants.py` that asserts `edit_file` is declared non-retryable and absent from `RETRYABLE_TOOLS`.
- `REQ-002`: a dispatch test that builds the retry-policy map from the real `edit_file` declaration, forces `try_acquire_execution` to raise, and asserts the refusal and a zero handler count; a second case asserts `write_file` still proceeds with `store_error` (the other tools unchanged).

## Documentation Impact
- `REQ-004`: `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` states the replay-safety criterion. ADR-004 is not edited: its exception text ("a retryable tool is replayable") becomes true by the declaration fix, so no decision text changes and no owner approval record is needed.

## Assumptions
- Declaring `edit_file` `never` is acceptable to the Agent: after the change an interrupted `edit_file` is reported as an error to the model instead of being replayed (judgment call; the owner may prefer another option, see UNK-01).
- The `idempotency_required: True` field stays (the mdq precedent keeps it with `never`); no validator rejects the combination (checked in Step 3).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner accepts losing interrupted-row replay for `edit_file` (alternative: a content precondition on the API). | No owner statement. | Owner review of this Plan before implementation. | False |
| UNK-02 | Whether `move_file` and `rag_delete_document` replay safely. | Read only, not tested. | Follow-up issue if the owner wants them audited. | False |
| UNK-03 | Whether any Agent flow relies on retrying an interrupted `edit_file`. | No search hit for such reliance beyond `_classify_retry_class`. | Confirm during implementation with the agent tests that name `edit_file`. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/file/write_tools.py` | Modify | Medium | 2 | High | file-write-mcp restart required |
| `scripts/shared/tool_constants.py` | Modify | Medium | 4 | High | all MCP servers and Agent restart (shared module) |
| `tests/shared/test_tool_constants.py` | Modify | Low | 5 | High | none |
| `tests/mcp_servers/test_mcp_dispatch.py` | Modify | Low | 11 | High | none |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Modify | Low | N/A | N/A | none |

## Design
- Decision: change the declaration only. Alternatives: (a) degraded-path-only exclusion in `dispatch.py` (second authority, leaves healthy replay); (b) content-hash precondition in the API (public contract change, out of scope).
- Compatibility: `edit_file` loses expired-lease replay and degraded fail-open; both are intended. Wire schema and healthy single-call behavior are unchanged.
- Consumer scan (`scan_change_consumers.py --seed edit_file`): ADR index test citations, `docs/22_mcp` matrices, `scripts/agent/tool_policy.py` docstring, `tool_result_formatter.py`, `write_service.py`, and tests naming `edit_file` — not affected: they use the name or safety tier, not the retry class.
- Predictable fallout: module size gate (both scripts files are far below 32768 B: 4784 B and 8178 B) not affected; no tool added; no generated block; pinned counts: `test_retryable_reference_equals_declared_retryable` compares sets and needs no count change.
- Persisted schema check: not affected (no DDL).

## Implementation steps
1. **Phase 1: Declaration**
   - [ ] Change the `edit_file` `retry_policy` to `never` (`REQ-001`; `scripts/mcp_servers/file/write_tools.py`).
   - [ ] Remove `edit_file` from `RETRYABLE_TOOLS` (`REQ-001`; `scripts/shared/tool_constants.py`).
2. **Phase 2: Tests**
   - [ ] Add the declaration test (`REQ-003`; `tests/shared/test_tool_constants.py`).
   - [ ] Add the store-failure dispatch test (`REQ-002`; `tests/mcp_servers/test_mcp_dispatch.py`).
3. **Phase 3: Documentation**
   - [ ] Add the replay-safety criterion sentence (`REQ-004`; `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`).
4. **Phase 4: Deployment & Verification**
   - [ ] Run `uv run pytest tests/shared/test_tool_constants.py tests/mcp_servers/test_mcp_dispatch.py -q` and the validation gates (`REQ-001`).
   - [ ] Hand off to `skills/deploy/SKILL.md` for file-write-mcp and shared-module restart; the change must be committed and pushed first, and deploying is the user's decision.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/shared/tool_constants.py`, `scripts/mcp_servers/file/write_tools.py` | Unit (drift test) | `uv run pytest tests/shared/test_tool_constants.py -q` | passes with the new declaration | Not run on host: no change exists at plan time; hand off to code-implementation |
| `scripts/mcp_servers/dispatch.py` behavior | Unit with real declaration | `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q` | new test passes, existing tests unchanged | Not run on host: new test absent at plan time; hand off to code-implementation |
| Changed lines under `scripts/` | Coverage | `uv run tox -e cov` then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | changed lines covered | Not run on host: diff-cover measures an existing diff; hand off to code-implementation |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Documentation checks | `uv run python tools/run_validation_gates.py` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: an Agent flow relied on replaying an interrupted `edit_file` → **Mitigation**: UNK-03 check in the agent tests; the model receives an explicit error instead of a silent replay.
- **Risk**: `scripts/shared/tool_constants.py` is a shared module, so the change touches every server's reference data → **Mitigation**: only one name is removed and the drift test compares it with the declarations.
- **Risk**: the owner prefers another option → **Mitigation**: UNK-01 is reviewed before the procedure documents are produced; the change is one declaration and independently revertable.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Declaration: `edit_file` non-retryable and reference set | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Tests: declaration test and store-failure dispatch test | Completed | 2026-12-24 | 2026-12-24 |  |
| 3 | Documentation: replay-safety criterion | Completed | 2026-12-24 | 2026-12-24 |  |
| 4 | Deployment and verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-102226_01_scripts_mcp_servers_file_write_tools.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-102226_02_scripts_shared_tool_constants.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-102226_03_tests_shared_test_tool_constants.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-102226_05_docs_41_db_db_09_mcp_dedup_and_execution_snapshot.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-095249_adrrev001_dedup-edit-fail-closed.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-095814
- **Evidence revision**: 89741823f58c0e5b20ce0c93aadfa747bdd0e957
- **Related target files**: `scripts/mcp_servers/file/write_tools.py`, `scripts/shared/tool_constants.py`, `tests/shared/test_tool_constants.py`, `tests/mcp_servers/test_mcp_dispatch.py`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes, Background (verification result) | `scripts/mcp_servers/file/write_tools.py` | 1 | AC-1 | `tests/shared/test_tool_constants.py`, `tests/mcp_servers/test_mcp_dispatch.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes, Background (verification result) | `scripts/shared/tool_constants.py` | 1 | AC-1 | `tests/shared/test_tool_constants.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes (regression test) | `tests/shared/test_tool_constants.py` | 2 | AC-3 | `tests/shared/test_tool_constants.py` | Derived from confirmed evidence |
| REQ-002 | Issue Acceptance Criteria 1-2 | `tests/mcp_servers/test_mcp_dispatch.py` | 2 | AC-2 | `tests/mcp_servers/test_mcp_dispatch.py` | Confirmed by repository evidence |
| REQ-004 | Issue Documentation Impact | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 3 | AC-4 | N/A: documentation only | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-102226 -->
