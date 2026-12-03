## Goal

Add the capacity reason code to the closed degraded reason-code vocabulary that both sides of the health contract read (REQ-007, AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/shared/mcp_health_contract.py`.

## Assumptions
- This module remains the only owner of health reason codes; the capacity code is added here rather than in a layer module.
- The set stays closed: an unknown code is rejected by `parse_health_body`, so the new code must be added to the set, not accepted as an arbitrary string.

## Design decisions
- One constant for the capacity code is added and included in `HEALTH_DEGRADED_REASON_CODES`, so the producer and the consumer read the same definition.
- Correction on ownership: the three codes already in the set are references to constants owned by other modules (`REASON_CONFIG_MISSING` by `shared.security.result_dto`, the two availability hints by `shared.mcp_health`); the capacity code has no owner elsewhere, so it is defined here as a `Literal` constant, following the style `shared.mcp_health` uses for the codes it owns. The comment block at `scripts/shared/mcp_health_contract.py:28-33` is corrected to say that this module owns the capacity code, because as written it reads as if every code in the set is owned elsewhere.
- Correction on the test shape: the pinned assertion at `tests/shared/test_mcp_health_contract.py:107-111` compares the set with two raw string literals, so the added member is asserted through the constant name, not as another copy. One parse case is added, so the closed set is exercised on the consumer side rather than only as a set equality: a body carrying the capacity code parses and reports it.
- No readiness logic is added here: the mapping from level to readiness lives in the health response and the Agent posture consumer (Plan rows 37 and 39).

## Alternatives considered
- Defining the capacity code in `scripts/mcp_servers/health_response.py` — rejected: that module is the mapping layer, and the closed vocabulary has one owner.

## Implementation
### Target file
`scripts/shared/mcp_health_contract.py`
### Procedure
- Add the capacity reason-code constant (new) and include it in `HEALTH_DEGRADED_REASON_CODES`.
### Method
- Follow the existing constant naming in this module, so the code reads as part of the same vocabulary.
### Details
- `_reason_codes` and `_capability_states` need no change: they already filter against the set.

### Companion test files
- `tests/shared/test_mcp_health_contract.py`
  - Procedure: add the capacity code to the assertion that pins the exact reason-code set.
  - Validation: `uv run pytest tests/shared/test_mcp_health_contract.py` reports the pinned set current.

## Compatibility considerations
- Correction on the importer count, verified with `tools/scan_import_graph.py shared.mcp_health_contract`: production fan-in is 6, as the document claims. Adding one code to the closed set is additive, and the existing codes keep their behavior.
- Verified against source: `parse_health_body()` rejects a code outside the set through `_reason_codes()` (`scripts/shared/mcp_health_contract.py:134`), so the new code must be added to the set; `_capability_states()` (`:152`) filters through the same set path and needs no change.
- The documentation of the closed vocabulary is updated by Plan row 48 in the same phase group.

## Security considerations
- No new boundary; the vocabulary only names a reason.

## Rollback considerations
- Revert the commit and the companion assertion together.

## Validation plan
- `uv run pytest tests/shared/test_mcp_health_contract.py`
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- The closed set includes the capacity code on both sides, and a capacity-critical store cannot be reported without it (AC-3).

## Out of Scope
- The health-body mapping, the readiness classification, and the documentation.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-04 | 2026-12-04 | HEALTH_REASON_CAPACITY_CRITICAL added as the Literal constant this module owns, and included in HEALTH_DEGRADED_REASON_CODES. The ownership comment at scripts/shared/mcp_health_contract.py:28-33 was corrected: the three existing codes are references to constants owned elsewhere, this code has no owner elsewhere. |
| 2 | Add or update tests per Validation plan (companion `tests/shared/test_mcp_health_contract.py`) | Completed | 2026-12-04 | 2026-12-04 | The pinned set assertion gained the code through the constant name rather than a string literal, and one case was added that parses a body carrying the capacity code in degraded_reasons and as a capability reason code, so the closed set is exercised on the consumer side. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-04 | 2026-12-04 | tests/shared/test_mcp_health_contract.py reports 13 passed (12 existing unchanged, 1 new); ruff, mypy, check_test_taxonomy, generate_reference_table --check, lint-imports (10 kept) and the validation gates pass. Importer count verified as production fan-in 6. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 2026-12-04 | — | documentation is Plan row 48, which documents the closed vocabulary at docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md; nothing to update in this row. |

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
- **Requirement ID**: `REQ-007`, `AC-3`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `scripts/shared/mcp_health_contract.py`, `tests/shared/test_mcp_health_contract.py`
