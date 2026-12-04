## Goal
- Apply the conversation-history reduction stage and recalculate after each compression or truncation, so the post-reduction counts feed the diagnostics (`REQ-002` reduction order, `REQ-006` recalculation after each reduction / `AC-2`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/agent/history.py` only.

## Assumptions
- The existing gate `self._token_limit > 0` in `_is_over_any_limit` (`scripts/agent/history.py:352`) means the token check is disabled when the configured value is `0`; that meaning is not reused for the new budget (plan row 1, `REQ-004`).
- The stage order comes from the model (row 7); this module supplies candidate units and receives the allowance, so the order is not duplicated here.
- Recalculation is currently per call rather than against the final payload (plan Evidence), so the change is where the count is taken, not what the compression does.

## Design decisions
- Add aggregate fields to `CompressResult` (`scripts/agent/history.py:52`): the post-reduction token count for this category and the number of units dropped by the stage. Both marked (new) here; they are counts, so the existing content-free shape is preserved.
- Keep `_fallback_truncate` (`scripts/agent/history.py:363`) dropping whole turn units only, and keep the protected tail rule; the protected set from row 7 is applied through the candidate selection in row 15.

## Alternatives considered
- Measuring the whole payload inside the history manager: rejected, that is the enforcement point's responsibility (row 10), and the history module cannot see tool schemas or tool results.

## Implementation
### Target file
`scripts/agent/history.py`

### Procedure
1. Add the two aggregate fields to `CompressResult` and populate them in `compress()` (`scripts/agent/history.py:315`) and in `_fallback_truncate()`.
2. Recalculate after each reduction: after the compression result is produced and after a fallback truncation, so the count reported to the diagnostics reflects the reduced history rather than the count before the stage.
3. Use the exact token count supplied by the enforcement point (row 11); when it is unavailable, record the fail-closed reason and do not decide on the estimate.

### Method
- Add fields and move where the count is taken; do not change compression behavior, the summary shape, or the protected-tail rule.

### Details
- `count_tokens` (`scripts/agent/history.py:208`) stays the estimate entry point; the decision path uses the exact count argument.
- Keep the file inside the 32,768 B gate (23,115 B at HEAD).

## Compatibility considerations
- `CompressResult` consumers read existing fields by name; adding defaulted fields keeps them working (plan Consumer scan).

## Security considerations
- Counts only (REQ-010); no message text, summary text or path enters the result fields.

## Rollback considerations
- Revert the commit; the row is two dataclass fields plus the recalculation placement.

## Validation plan
- `uv run pytest tests/agent/test_history_manager.py` — the stage reports post-reduction counts and the protected units are never dropped (plan Tests, `REQ-002` / `AC-2`).
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- Every compression or truncation reports the post-reduction token count and the dropped-unit count, and a reduction changes the value the enforcement point sees.
- The zero-limit disable behavior for the existing configured field is unchanged.

## Out of Scope
- The budget model and stage order (row 7), the enforcement call (row 10), the exact-tokenizer failure signal (row 11), candidate ordering (row 15), the display of post-reduction counts (rows 16, 17, 21), prose documentation (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the aggregate fields to `CompressResult` and populate them | Pending | — | — | Needs row 7's model |
| 2 | Recalculate after each compression and truncation | Pending | — | — | Exact count supplied by row 11 |
| 3 | Extend `tests/agent/test_history_manager.py` with the post-reduction count and protected-unit cases | Pending | — | — | |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-002` (old conversation history stage), `REQ-006` (recalculate after each compression or truncation) / `AC-2`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `scripts/agent/history.py`
