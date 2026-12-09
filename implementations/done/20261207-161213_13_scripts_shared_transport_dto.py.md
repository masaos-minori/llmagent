## Goal
Document and validate `ToolCallResult.error_type` as a registry code, keeping the existing transport values as fallbacks, so the field the Agent's audit record stores as `error_code` is conformant to the closed vocabulary (REQ-010).

## Scope
**Release unit**: Code carrier and audit derivation
One shared DTO module. The field is not renamed and no new field is added.

## Assumptions
- The docstring lists transport classes only (`scripts/shared/transport_dto.py:53-63`, the field at `:63`: `"transport" | "tool" | "routing" | ""`), and `from_transport` (`:87-119`) sets `error_type` at `:114` without validating the value, so a server-reported code enters the DTO unvalidated today.
- The fallback values `tool`, `transport`, and `routing` are already closed-set members, so the carrier stays vocabulary-conformant with the plan's owner decision of 2026-12-07; the change is the added documentation and the validation step.
- Placement (plan UNK-05, resolved by the owner 2026-12-08 as amendment row 35): the code vocabulary lives in `scripts/shared/error_codes.py` and `scripts/audit_store/events.py` derives `ERROR_CODES` from it, so this row validates against the shared-side source and no `shared → audit_store` import is created. `shared` is the lowest layer and cannot read `audit_store` (`skills/DESIGN.md` Import layer contract; the layer comment at `.importlinter:21` records only `audit_store → shared`). Recorded as the pattern `scripts/shared/write_outcome.py` and `WRITE_OUTCOME_VALUES` already use (`scripts/audit_store/events.py:32,58`). The recorded baseline is 10 kept contracts.
- The plan lists `tests/agent/test_tool_models.py` as this row's companion (Plan row 27).
- No `docs/` Needs-Confirmation marker is added by this document, so `tools/check_needs_confirmation_inventory.py` is not triggered by it.

## Design decisions
- The DTO validates the value against the shared code vocabulary and keeps the empty string as "no code reported", so a success path with no code stays valid (`scripts/shared/transport_dto.py:63` documents `""` on success).
- An out-of-vocabulary value is refused the same way an out-of-vocabulary write outcome is refused in the transport parser (`scripts/shared/http_transport.py:153-156`): the value is not echoed into the message, because the code is the machine-readable fact and message text is display only.
- The docstring is rewritten as the rule (the field is the stable code, with the transport classes as fallbacks), not as a list of transport classes, so the reader of the DTO sees the registry relationship.

## Alternatives considered
- Accept any string in the DTO and validate only in the transport parser (row 14): rejected, because the DTO is the boundary the Agent's audit record reads, and an unvalidated field lets a non-registry value reach `error_code` (`scripts/agent/tool_audit.py:488`).
- Import `ERROR_CODES` from `scripts/audit_store/events.py` inside the shared DTO: rejected under the import-layer contract, and replaced by the countermeasure above.

## Implementation
### Target file
`scripts/shared/transport_dto.py`
### Procedure
1. Document `error_type` as the stable code from the closed code vocabulary, with `transport`, `tool`, and `routing` as the fallback values and `""` as no code reported (`scripts/shared/transport_dto.py:53-63`).
2. Validate the value against the shared code vocabulary in `from_transport` (`scripts/shared/transport_dto.py:87-119`), refusing a value outside it without echoing the value into the message. The factory gains the `error_type` keyword parameter, default `""`, so the code row 14 parses can reach the DTO; when nothing is reported the existing derivation stays, so the pins at `tests/shared/test_transport_dto.py:32` and `:40` keep passing.
3. Keep the existing fallback values accepted, so current transport error paths keep passing.

### Method
Docstring statement plus one validation step in an existing factory; no new field, no new module beyond the shared vocabulary placement the countermeasure requires.

### Details
- The field type stays `str`, because the vocabulary is a closed set validated at the boundary rather than a `Literal` of transport classes.
- The shared vocabulary placement is the same decision as row 3's subset relation and row 14's parser validation; the three rows must be written from one owner decision.

### Companion test files
- `tests/agent/test_tool_models.py` (Plan row 27)
  - Procedure: add the closed-set code case for `error_type`. The file imports `WriteOutcome` (`tests/agent/test_tool_models.py:20`) and builds events with `_event()` (`:23-35`), and asserts no `error_type` today, so the assertion is added rather than replaced; the derivation-rule assertion is paired with `tests/agent/test_tool_audit.py:735-744`, whose pin is the `error_code` assertion at `:741`, the asserted case the plan names.
  - Validation: `uv run pytest tests/agent/test_tool_models.py -q`.

## Compatibility considerations
- `tests/agent/test_tool_audit.py:746-756` parametrizes `error_type` over `""` and `"tool"`, both registry members, so it must keep passing.
- `tests/shared/test_http_transport.py` is a baseline unclassified entry (`tools/test_taxonomy_baseline.txt`, reason `issues/done/20261119-145310_cliplc012_characterization-test-split.md`), so no taxonomy marker change is claimed.
- `tests/agent/test_tool_models.py` was a baseline entry of the same reason. The added case is a contract case with a requirement citation, so the module mixes kinds and the baseline entry is removed; the module keeps its characterization identity through `pytestmark = pytest.mark.characterization` and the added case carries `pytest.mark.contract` individually, which is the pattern the taxonomy rule requires for a mixed module.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

## Security considerations
- Refusing a value outside the closed vocabulary at the DTO boundary is what keeps raw exception text from becoming an audit value (`docs/91_security/security_01_architecture-and-trust-boundaries.md`, REQ-010, AC-5).

## Rollback considerations
N/A: revert the commit; the field is written by rows 9 and 10 and read by rows 14, 15, and 16, so the rollback is the whole release unit.

## Validation plan
- `uv run ruff check scripts/shared/transport_dto.py`, `uv run mypy scripts/shared/transport_dto.py`.
- `uv run pytest tests/agent/test_tool_models.py -q`.
- `uv run lint-imports` (10 kept contracts; re-run after the placement decision recorded in Assumptions).
- `uv run python tools/check_docstrings.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `error_type` is documented as the registry code, the DTO validates it against the vocabulary, and the existing transport fallbacks stay accepted (REQ-010, AC-4, AC-5).

## Out of Scope
- The response model field (row 9) and the transport parser (row 14).
- The audit-record derivation (rows 15, 16).
- The documented carrier statement, which is row 30.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-215000 | 20261208-215500 | Step 3b recorded before implementation: placement resolved by plan UNK-05 (amendment row 35), so validation reads the shared-side code vocabulary in `scripts/shared/error_codes.py`, and the citation for the factory is `:87-119`. The factory gains the `error_type` keyword parameter with an empty default, because without an input the value this row validates can never reach the DTO; the derived fallback stays when nothing is reported, so `tests/shared/test_transport_dto.py:32` and `:40` keep passing. Implemented: the class docstring states the field is the registry code the audit record stores as `error_code`, and the factory validates the value against the vocabulary without echoing it. |
| 2 | Add or update tests per Validation plan | Completed | 20261208-215500 | 20261208-215800 | Companion is Plan row 27. Class `TestErrorTypeIsTheCodeCarrier` added with five contract cases: a reported code is carried unchanged, the `tool` fallback stays when nothing is reported, success keeps the empty value, an out-of-vocabulary value is refused without echoing it, and the derivation rule resolves the carried code for `nonzero_exit`, the case the plan names, paired with `tests/agent/test_tool_audit.py:741`. The module mixes kinds, so its baseline entry in `tools/test_taxonomy_baseline.txt` is removed and `pytestmark = pytest.mark.characterization` keeps the module kind; `import pytest` is added for the refusal case. No pin replaced. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-215800 | 20261208-220000 | ruff format and check, mypy on the module and on the whole source set, lint-imports (10 kept, 0 broken), check_docstrings, check_test_taxonomy (no findings after the baseline entry removal), check_mock_patch_targets and run_validation_gates pass. `tests/agent/test_tool_models.py` 10 passed, `tests/shared/test_transport_dto.py` 17 passed, and the consumer files `tests/shared/test_http_transport.py`, `tests/agent/test_tool_audit.py`, `tests/shared/test_tool_transport_invoker.py`, `tests/shared/test_tool_transport_invoker_merge.py`, `tests/shared/test_tool_executor.py`, `tests/shared/test_tool_executor_order.py`, `tests/agent/test_tool_approval_repos.py` pass, 247 together. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is row 30 of the Plan, which has its own procedure document. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Import-layer conflict: `scripts/shared` cannot read `ERROR_CODES` from `scripts/audit_store/events.py` (`skills/DESIGN.md` Import layer contract). Countermeasure recorded in Assumptions. | Yes (2026-12-08) | Resolved by plan UNK-05 / amendment row 35: the vocabulary is the shared-side source (`scripts/shared/error_codes.py`) that `audit_store` derives, the same pattern `WRITE_OUTCOME_VALUES` uses. |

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
- **Related target files**: `scripts/shared/transport_dto.py`, `tests/agent/test_tool_models.py`
