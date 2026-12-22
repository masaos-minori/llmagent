# Procedure 05 — `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`

## Goal

Name `AuditStore` as the second instance shipping the single authorized cross-thread connection
exception, alongside `StateStore`, in the Threading boundary paragraph (REQ-003).

## Scope
**Release unit**: N/A: no release unit (the Plan lists no release units)
- Execution order (memo3 Batch 8): execute after rows 01-03; the paragraph was edited by Batch 7 row 09 in the same batch - this row extends it, it does not restate row 09's content
row 09 in the same batch — this row extends it, it does not restate row 09's content.

## Assumptions
- Current paragraph (verified 2026-12-22): "`agent/workflow/state_store.py`'s `StateStore` is the
  instance that ships this exception: ... used sequentially under one per-instance operation lock ...
  Every other turn-boundary write keeps the per-call pattern inside the worker thread."
- `AuditStore`'s lock is held for the full append transaction, not per statement — the paragraph
  must state the granularity because the audit append ordering contract depends on it.

## Design decisions
- Change the sentence from naming one instance to naming the two shipping instances:
  `StateStore` (workflow turn path, per-operation lock) and `audit_store/store.py`'s `AuditStore`
  (append path, lock held for the whole append transaction). The enforcement sentence that relied
  on single-thread ownership for the audit path is replaced by serialization under the lock.
- Keep the paragraph length close to its current form; no other Threading boundary content changes
  (store-offload single worker and the synchronous halt-write exception are row 09's edits).

## Implementation
### Target file
`docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`

### Procedure
- Edit the exception paragraph per Design decisions; confirm the audit-append executor sentence that
  follows still reads consistently with the reworded exception.

## Compatibility considerations
- `tools/check_docs_consistency.py --domain db` green; `check_docs_structure.py` green.

## Security considerations
N/A.

## Rollback considerations
Revert the paragraph to the row 09 state.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain db` after the edit; per-file gates.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-22 | 2026-12-22 | Threading boundary exception paragraph now names two shipping instances: `StateStore` (per-operation lock) and `audit_store/store.py`'s `AuditStore` (lock held for the whole append transaction, because the append ordering contract depends on transaction granularity). The audit-append executor sentence that follows still reads consistently; row 09's store-offload and synchronous-halt-write sentences are untouched. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Prose claim; verified by `tools/check_docs_consistency.py --domain db`. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-22 | 2026-12-22 | `check_docs_consistency.py --domain db` green after the edit (run once covering rows 04 and 05); `check_docs_structure.py`, `check_docs_quality.py`, `check_docs_content_policy.py --strict`, `check_docs_japanese.py` green via the fast gate run. Shared batch-end run: Pass (exit 0, 2026-12-22, `/tmp/opencode/full_gate4.log`); `lint-imports` 10 kept. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This row is the documentation change. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Completion criteria
See row Validation plan; plus the shared Batch 8 gate: targeted suites green, per-file gates green, batch-end full suite + diff-cover pass once with Batch 7.

## Out of Scope
Per the plan's Out-of-Scope list: Writer-process runtime path, maintenance path and its comment, client/Writer protocol behavior. 

## Alternatives considered
- Adding a second paragraph instead of extending the exception sentence: rejected — the paragraph is the
  single home of the exception instances.

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-003
- **Source issue**: `issues/done/20261222-121348_auditrev001_audit-store-lock.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261222-121423_auditrev001_audit-store-cross-thread-lock.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
