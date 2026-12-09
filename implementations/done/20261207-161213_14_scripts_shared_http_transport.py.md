## Goal
Parse and validate the reported code on both the success path and the tool-error path, so a server-reported code is checked against the code vocabulary while `tool` stays the fallback when the server reports nothing (REQ-010).

## Scope
**Release unit**: Code carrier and audit derivation
One shared transport module. The read of `detail` as the display reason is unchanged.

## Assumptions
- The parser validates `write_outcome` against the vocabulary and never reads a code today (`scripts/shared/http_transport.py:147-156`, the check at `:153`); `_tool_error_result` (`:173-197`) carries no code, and the caller sets `error_type="tool"` (`:318-323`, at `:322`).
- `detail` stays the display reason the transport reads (`scripts/shared/http_transport.py:184-186`), so the code is read as a separate key, following the response-body shape the plan states in row 31 (`docs/22_mcp/mcp_02_01_endpoints-and-transport.md:72-75`). Step 3b: the key is the response-model field name row 9 wrote, `error_type` (`scripts/mcp_servers/models.py:92-97`), not a key named `code`.
- Placement (plan UNK-05, resolved by the owner 2026-12-08 as amendment row 35): the same decision as row 13 — the code vocabulary is the shared-side source `scripts/shared/error_codes.py` that `scripts/audit_store/events.py` derives (`scripts/audit_store/events.py:32,58`), so this row validates against that source and no `shared → audit_store` import is created; `shared` is the lowest layer and cannot read `audit_store` (`skills/DESIGN.md` Import layer contract, the `.importlinter:21` layer comment).
- The plan lists `tests/shared/test_http_transport.py` as this row's companion (Plan row 24).
- No `docs/` Needs-Confirmation marker is added by this document.

## Design decisions
- The code is validated only when the server reports one; an absent code keeps the existing `tool` fallback, so no current response changes meaning (the plan keeps the fallback explicitly).
- The validation is the same refusal rule the write-outcome check uses (`scripts/shared/http_transport.py:153-156`): an out-of-vocabulary value is a protocol error and is not echoed into the message.
- The success path and the tool-error path share one validation helper, so a code read from either path is checked by the same rule.

## Alternatives considered
- Validate only on the tool-error path: rejected, because the plan requires both paths, and a success response can carry a code for a completed-but-failed run (REQ-011's case).
- Replace the `tool` fallback with `dispatch_error`: rejected, because existing tests pin `error_type == "tool"` when the server reports nothing (`tests/shared/test_http_transport.py:455,471,480,660`), and the plan keeps the fallback. The empty-value case at `:647` is a separate pin and stays as it is.

## Implementation
### Target file
`scripts/shared/http_transport.py`
### Procedure
1. Read the reported code from the response body as a separate key, keeping `detail` as the display reason (`scripts/shared/http_transport.py:184-186`).
2. Validate the reported code against the shared code vocabulary on the success path next to the existing `write_outcome` check (`scripts/shared/http_transport.py:147-165`), refusing an out-of-vocabulary value without echoing it.
3. Apply the same check on the tool-error path and keep `error_type="tool"` when the server reports nothing (`scripts/shared/http_transport.py:318-323`). Step 3b: on this path the check is placed after the tolerant parse block, because the existing `except ValueError` at `:190` would otherwise swallow the refusal; the caller's literal at `:322` cannot overwrite the parsed value, so it uses the value the DTO derived, which is `tool` when nothing was reported.

### Method
One parse addition and one validation helper call in the existing parse paths; no status or message change.

### Details
- The parsed result carries the code into the DTO through the `error_type` parameter row 13 added to `from_transport` (`scripts/shared/transport_dto.py:104`), so the DTO validation in row 13 and the parser here accept the same values; the two rows read the same shared vocabulary source.
- The refusal message does not include the offending value, matching the write-outcome rule at `scripts/shared/http_transport.py:154-156`.

### Companion test files
- `tests/shared/test_http_transport.py` (Plan row 24)
  - Procedure: add the case that the reported code is parsed and validated on both paths, and keep the `tool` fallback assertions at `tests/shared/test_http_transport.py:455,471,480,660` unchanged. Add the out-of-vocabulary refusal in the shape of the existing vocabulary test `test_value_outside_the_vocabulary_raises` at `tests/shared/test_http_transport.py:763-772` (`TestResponseWriteOutcomeParsing`, `:715`), asserting that the message does not echo the value.
  - Validation: `uv run pytest tests/shared/test_http_transport.py -q`.

## Compatibility considerations
- The four pinned `error_type == "tool"` assertions (`tests/shared/test_http_transport.py:455,471,480,660`) must keep passing, so the fallback behavior cannot change.
- `tests/shared/test_http_transport.py` was a baseline unclassified entry (`tools/test_taxonomy_baseline.txt`, reason `issues/done/20261119-145310_cliplc012_characterization-test-split.md`). The added cases carry a requirement citation, so the module becomes mixed and the baseline entry is removed: `pytestmark = pytest.mark.characterization` keeps the module kind and the added cases carry `pytest.mark.contract` individually. This is the owner's taxonomy decision of 2026-12-08, applied to rows 13, 14, 16 and 28 (the same handling `tests/agent/test_tool_models.py` received in row 13).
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-220500 | 20261208-221000 | Step 3b recorded before implementation. Citations verified, no drift: the write-outcome check is at `:153`, `detail` is read at `:184-186`, the tool-level caller sets the fallback at `:322`, the pins are at `tests/shared/test_http_transport.py:455,471,480,660` plus the empty-value pin at `:647`, and the vocabulary test is at `:763-772` inside `TestResponseWriteOutcomeParsing` at `:715`. Two corrections. The key the parser reads is the response-model field name `error_type` (`scripts/mcp_servers/models.py:92-97`), not a key named code, because row 9 named the field that way. On the tool-error path the vocabulary check sits after the tolerant parse block, because the existing `except ValueError` at `:190` would swallow the refusal, and the caller at `:322` no longer overwrites the parsed value, so the fallback is the value the DTO derived. Implemented: one helper `_validate_reported_code` reads the reported code and refuses a value outside the vocabulary without echoing it, and both parse paths pass the code to `from_transport`. |
| 2 | Add or update tests per Validation plan | Completed | 20261208-221000 | 20261208-221500 | Companion is Plan row 24. Class `TestResponseErrorCodeParsing` added with five contract cases: the code is carried on the success path, carried on the tool-error path with `detail` still the display reason, the tool fallback stays when nothing is reported, and the refusal is asserted on both paths as a protocol error at stage response with the message not echoing the value, in the shape of `test_value_outside_the_vocabulary_raises`. No pin replaced; the pins moved to `:457,473,482,662` and the empty-value pin to `:649` by the module marker. Taxonomy: the added cases carry a requirement citation, so the module is mixed, `pytestmark = pytest.mark.characterization` keeps the module kind, the cases carry `pytest.mark.contract`, and the baseline entry is removed, per the owner's decision of 2026-12-08 recorded in Compatibility. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-221500 | 20261208-222500 | ruff format and check, mypy on the module and on the whole source set, lint-imports (10 kept, 0 broken), check_docstrings, check_test_taxonomy (no findings after the baseline entry removal), check_mock_patch_targets and run_validation_gates pass. `tests/shared/test_http_transport.py` passes 65, three consecutive runs with the same result, together with `tests/shared/test_transport_dto.py` and `tests/agent/test_tool_models.py` at 92. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is row 31 of the Plan, which has its own procedure document. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Import-layer conflict shared with row 13: the shared transport cannot read the code set owned by `scripts/audit_store/events.py` without reversing `audit_store → shared`. Countermeasure recorded in Assumptions. | Yes (2026-12-08) | Resolved by plan UNK-05 / amendment row 35: the vocabulary is the shared-side source `scripts/shared/error_codes.py` that `audit_store` derives. |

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
