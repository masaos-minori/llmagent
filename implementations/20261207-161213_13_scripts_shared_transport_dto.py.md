## Goal
Document and validate `ToolCallResult.error_type` as a registry code, keeping the existing transport values as fallbacks, so the field the Agent's audit record stores as `error_code` is conformant to the closed vocabulary (REQ-010).

## Scope
**Release unit**: Code carrier and audit derivation
One shared DTO module. The field is not renamed and no new field is added.

## Assumptions
- The docstring lists transport classes only (`scripts/shared/transport_dto.py:53-63`, the field at `:63`: `"transport" | "tool" | "routing" | ""`), and `from_transport` does not validate the value (`:87-118`), so a server-reported code enters the DTO unvalidated today.
- The fallback values `tool`, `transport`, and `routing` are already `ERROR_CODES` members, so the carrier stays registry-conformant with the plan's owner decision of 2026-12-07; the change is the added documentation and the validation step.
- Finding (pending owner confirmation): validating against the registry requires `scripts/shared/` to read `ERROR_CODES` from `scripts/audit_store/events.py`, which reverses the documented dependency direction (`audit_store → shared` in `rules/env.md` Architecture; `skills/DESIGN.md` Import layer contract forbids importing a lower layer from a higher one). The plan's Architecture analysis records that the change adds no new layer crossing, so this row cannot be validated as written. Countermeasure: keep the code vocabulary as a shared-side source that `scripts/audit_store/events.py` derives, the same pattern `scripts/shared/write_outcome.py` and `WRITE_OUTCOME_VALUES` already use (`scripts/audit_store/events.py:32`), and validate against that shared source here. `uv run lint-imports` must be re-run after the owner confirms the placement; the recorded baseline is 10 kept contracts.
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
2. Validate the value against the shared code vocabulary in `from_transport` (`scripts/shared/transport_dto.py:87-118`), refusing a value outside it without echoing the value into the message.
3. Keep the existing fallback values accepted, so current transport error paths keep passing.

### Method
Docstring statement plus one validation step in an existing factory; no new field, no new module beyond the shared vocabulary placement the countermeasure requires.

### Details
- The field type stays `str`, because the vocabulary is a closed set validated at the boundary rather than a `Literal` of transport classes.
- The shared vocabulary placement is the same decision as row 3's subset relation and row 14's parser validation; the three rows must be written from one owner decision.

### Companion test files
- `tests/agent/test_tool_models.py` (Plan row 27)
  - Procedure: add the registry-code case for `error_type`. The file imports `WriteOutcome` (`tests/agent/test_tool_models.py:20`) and builds events from it (`:22-24`), and asserts no `error_type` today, so the assertion is added rather than replaced; the derivation-rule assertion is paired with `tests/agent/test_tool_audit.py:735-744`, which is the asserted case the plan names.
  - Validation: `uv run pytest tests/agent/test_tool_models.py -q`.

## Compatibility considerations
- `tests/agent/test_tool_audit.py:746-756` parametrizes `error_type` over `""` and `"tool"`, both registry members, so it must keep passing.
- `tests/shared/test_http_transport.py` is a baseline unclassified entry (`tools/test_taxonomy_baseline.txt:198`, reason `issues/done/20261119-145310_cliplc012_characterization-test-split.md`), so no taxonomy marker change is claimed.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Pending owner confirmation: validating against the registry from the shared layer needs the code vocabulary placed in `scripts/shared/` (see Assumptions); the plan's Architecture analysis records no new layer crossing. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Companion is Plan row 27. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is row 30 of the Plan. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Import-layer conflict: `scripts/shared` cannot read `ERROR_CODES` from `scripts/audit_store/events.py` (`rules/env.md` Architecture, `skills/DESIGN.md` Import layer contract). Countermeasure recorded in Assumptions. | Unresolved | — |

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
