## Goal
- Persist the budget and reduction reasons as aggregate-only diagnostic content through the existing field filter, so no prohibited content can enter a stored record (`REQ-009` reason recording, `REQ-010` aggregate-only / `AC-3`, `AC-4`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/agent/diagnostic_store.py` only.

## Assumptions
- The existing write path already redacts and encrypts: `_filter_sensitive_fields()` (`scripts/agent/diagnostic_store.py:52`) and `_encrypt_content()` (`scripts/agent/diagnostic_store.py:83`) are applied inside `save()` (`scripts/agent/diagnostic_store.py:123`), so the new content goes through them unchanged.
- No schema change: `session_diagnostics` keeps its shape, so `rules/persisted-schema-change.md` does not apply (plan Reference Files).
- Whether `/debug verbose` reads the reasons from the store or from the in-memory view is decided at implementation (UNK-04); this row provides only the aggregate write path, so no display code is added here.

## Design decisions
- Add one method, `save_budget_reason` (new), that takes the reason code and the aggregate counts produced by the budget model (row 7) and writes them through `save()`, following the shape of the existing event writers `save_partial_completion()` (`scripts/agent/diagnostic_store.py:242`) and `save_transport_failure()` (`scripts/agent/diagnostic_store.py:259`).
- The stored content is built from codes and counts only; no message list, no file path and no tool result is passed in.

## Alternatives considered
- Storing the per-category content lengths as a serialized excerpt for operator convenience: rejected by `REQ-010` and by the redaction rule this module already enforces.

## Implementation
### Target file
`scripts/agent/diagnostic_store.py`

### Procedure
1. Add `save_budget_reason` (new) with the reason code and the aggregate counts as arguments.
2. Call `save()` so the redaction and encryption policy apply; keep the existing behavior that raises `RuntimeError` rather than persisting unredacted content (`scripts/agent/diagnostic_store.py:135`).
3. Do not add a new table, column or storage format.

### Method
- Add one writer; change no existing writer or filter.

### Details
- The reason codes are the constants defined by row 7, so the stored strings match what the display rows render.

## Compatibility considerations
- Existing tests in `tests/agent/test_diagnostic_store_security.py` cover the filter behavior; the new writer must pass them unchanged.

## Security considerations
- This row is the storage half of `REQ-010`: repository text, Episodic contents, secrets, personal data and raw tool results cannot enter the record because the arguments are codes and counts, and the filter still runs.

## Rollback considerations
- N/A: revert the commit; the row is one method.

## Validation plan
- `uv run pytest tests/agent/test_diagnostic_store_security.py` — the secret-safety contract for the new content shape: no prohibited content appears in a stored record (plan Tests, `REQ-010` / `AC-3`).
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- A budget reason is stored as aggregate content only, and the existing redaction and encryption behavior still applies to it.
- The security tests pass with the new writer covered.

## Out of Scope
- The reason codes themselves (row 7), the display decision between store and view (UNK-04, row 22), the schema (`rules/persisted-schema-change.md`, not applicable), prose documentation (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `save_budget_reason` (new) writing through `save()` | Pending | — | — | Needs row 7's reason codes |
| 2 | Extend `tests/agent/test_diagnostic_store_security.py` with the aggregate-content case | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-009` (reason recording), `REQ-010` (aggregate-only stored record) / `AC-3`, `AC-4`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `scripts/agent/diagnostic_store.py`
