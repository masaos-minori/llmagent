## Goal
Parse and validate the reported code on both the success path and the tool-error path, so a server-reported code is checked against the code vocabulary while `tool` stays the fallback when the server reports nothing (REQ-010).

## Scope
**Release unit**: Code carrier and audit derivation
One shared transport module. The read of `detail` as the display reason is unchanged.

## Assumptions
- The parser validates `write_outcome` against the vocabulary and never reads a code today (`scripts/shared/http_transport.py:147-165`); `_tool_error_result` keeps `error_type="tool"` (`scripts/shared/http_transport.py:173-197`, `:318-323`).
- `detail` stays the display reason the transport reads (`scripts/shared/http_transport.py:184-186`), so the code is read as a separate key, following the response-body shape the plan states in row 31 (`docs/22_mcp/mcp_02_01_endpoints-and-transport.md:72-75`).
- The same placement finding as row 13 applies here: validating against the registry requires `scripts/shared/` to read the code vocabulary that `scripts/audit_store/events.py` owns, which reverses the documented direction (`audit_store → shared` in `rules/env.md` Architecture). The countermeasure recorded in row 13 — the code vocabulary as a shared-side source that `audit_store/events.py` derives, as `scripts/shared/write_outcome.py` already is at `scripts/audit_store/events.py:32` — is the one this row relies on. Pending owner confirmation.
- The plan lists `tests/shared/test_http_transport.py` as this row's companion (Plan row 24).
- No `docs/` Needs-Confirmation marker is added by this document.

## Design decisions
- The code is validated only when the server reports one; an absent code keeps the existing `tool` fallback, so no current response changes meaning (the plan keeps the fallback explicitly).
- The validation is the same refusal rule the write-outcome check uses (`scripts/shared/http_transport.py:153-156`): an out-of-vocabulary value is a protocol error and is not echoed into the message.
- The success path and the tool-error path share one validation helper, so a code read from either path is checked by the same rule.

## Alternatives considered
- Validate only on the tool-error path: rejected, because the plan requires both paths, and a success response can carry a code for a completed-but-failed run (REQ-011's case).
- Replace the `tool` fallback with `dispatch_error`: rejected, because existing tests pin `error_type == "tool"` when the server reports nothing (`tests/shared/test_http_transport.py:471,480,647,660`), and the plan keeps the fallback.

## Implementation
### Target file
`scripts/shared/http_transport.py`
### Procedure
1. Read the reported code from the response body as a separate key, keeping `detail` as the display reason (`scripts/shared/http_transport.py:184-186`).
2. Validate the reported code against the shared code vocabulary on the success path next to the existing `write_outcome` check (`scripts/shared/http_transport.py:147-165`), refusing an out-of-vocabulary value without echoing it.
3. Apply the same check on the tool-error path and keep `error_type="tool"` when the server reports nothing (`scripts/shared/http_transport.py:318-323`).

### Method
One parse addition and one validation helper call in the existing parse paths; no status or message change.

### Details
- The parsed result carries the code into the DTO, so the DTO validation in row 13 and the parser here must accept the same values; the two rows read the same shared vocabulary source.
- The refusal message does not include the offending value, matching the write-outcome rule at `scripts/shared/http_transport.py:154-156`.

### Companion test files
- `tests/shared/test_http_transport.py` (Plan row 24)
  - Procedure: add the case that the reported code is parsed and validated on both paths, and keep the `tool` fallback assertions at `tests/shared/test_http_transport.py:471,480,647,660` unchanged. Add the out-of-vocabulary refusal in the shape of the existing vocabulary test around `tests/shared/test_http_transport.py:741-746`, asserting that the message does not echo the value.
  - Validation: `uv run pytest tests/shared/test_http_transport.py -q`.

## Compatibility considerations
- The four pinned `error_type == "tool"` assertions must keep passing, so the fallback behavior cannot change.
- `tests/shared/test_http_transport.py` is a baseline unclassified entry (`tools/test_taxonomy_baseline.txt:198`, reason `issues/done/20261119-145310_cliplc012_characterization-test-split.md`), so no taxonomy marker change is claimed.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

## Security considerations
- A code outside the closed vocabulary is a protocol error, and refusing it without echoing the value is what keeps raw server text out of the Agent's record (`docs/91_security/security_01_architecture-and-trust-boundaries.md`, AC-5).

## Rollback considerations
N/A: revert the commit; the parser reads the field rows 9 and 10 write, so the rollback is the whole release unit.

## Validation plan
- `uv run ruff check scripts/shared/http_transport.py`, `uv run mypy scripts/shared/http_transport.py`.
- `uv run pytest tests/shared/test_http_transport.py -q`.
- `uv run lint-imports` (10 kept contracts; re-run after the placement decision recorded in Assumptions).
- `uv run python tools/check_docstrings.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Both paths validate the reported code against the vocabulary, the `tool` fallback is preserved, and the tests assert the refusal case and the pinned fallback (REQ-010, AC-5).

## Out of Scope
- The code vocabulary and the shell subset (rows 2, 3).
- The DTO field and its validation (row 13).
- The documented response-body shape (row 31).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Shares the pending placement decision recorded in row 13: validation reads the shared-side code vocabulary, not `scripts/audit_store/events.py` directly. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Companion is Plan row 24. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is row 31 of the Plan. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Import-layer conflict shared with row 13: the shared transport cannot read the registry owned by `scripts/audit_store/events.py` without reversing `audit_store → shared`. Countermeasure recorded in Assumptions. | Unresolved | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-010
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `scripts/shared/http_transport.py`, `tests/shared/test_http_transport.py`
