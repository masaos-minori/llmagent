## Goal
- Make `scripts/shared/mcp_dedup_schema.py` state the re-export rule that the facade now follows and correct its stale module-size-gate value, while keeping the three state vocabularies as the definitions this module owns.

## Scope
**Release unit**: N/A: not part of a release unit

- The gate-value correction and the consumer-based re-export statement (`REQ-007`), and the statement that this module is the definition owner the contract test reads (`REQ-004`).

## Assumptions
- The change is docstring text only: the Plan's sweep dry-run reports nothing to remove in this file, because its stale paragraph is a factual claim about a gate value rather than a provenance note, so it is reworded by hand.
- The three vocabularies and their member values are exactly as recorded in the Plan at HEAD: seven start states, seven acquisition states and three terminal states, and no consumer imports a name this module stops exposing, because this module's own exports do not change.
- `tools/generate_reference_table.py` reads `_USER_VERSION` from this file through the AST, not through the facade, so the generated-reference contract is independent of the docstring edit.

## Design decisions
- The vocabulary ownership is stated where the definitions live: the docstring names this module as the owner of the canonical DDL, the schema fingerprint and the start, acquisition and terminal state vocabularies, and states that a contract test reads them from here. That replaces the old sentence that describes the facade as the place consumers reach them, which no longer describes the surface after the facade row removes the three entries (`REQ-004`, `REQ-007`).
- The re-export rule is stated once, as a rule and not as a list: the facade re-exports a name from this module only when a consumer imports it. This is the same sentence shape the facade row writes, so one rule has one wording per module and neither docstring enumerates names.
- The gate sentence names the size-gate tool's current default rather than the historical value, so the statement is about the gate that exists today (`REQ-007`).
- No member of any vocabulary is added, removed or renamed: the `pending` row-state gap stays a handoff to the call-state contract owner (`UNK-04`), and the vocabulary contents stay exactly what the ADR-level contract and the DDL CHECK constraint already describe.

## Alternatives considered
- Keep the facade-centred sentence and add a note that three names are no longer re-exported: rejected because it would describe the removed state as the exception rather than state the rule, and would need updating again by the next surface change.
- Move the vocabularies into the facade module to keep them reachable through it: rejected because this module is the named owner and the facade row's whole point is that a name nobody imports is not part of the facade (`REQ-004`).
- Extend a vocabulary to cover `pending`: rejected for this Plan; the gap is reported to the contract owner, and extending a vocabulary changes the contract the refusals enforce (`UNK-04`).

## Implementation
### Target file
`scripts/shared/mcp_dedup_schema.py`

### Procedure
- Replace the stale gate value in the opening paragraph with the size-gate tool's current default, keeping the sentence about the split from the facade module (`REQ-007`).
- Replace the closing sentence of that paragraph with the two statements this row owns: this module owns the canonical DDL, the schema fingerprint and the start, acquisition and terminal state vocabularies, and the facade re-exports a name from here only where a consumer imports it.
- Keep the vocabulary definitions, their comments, `RESULT_MAX_CHARS`, `RESULT_PREVIEW_CHARS`, `_USER_VERSION`, `_INSTALL_MARKER_NAME`, `_SCHEMA`, `_STORE_META_SCHEMA`, `_ATTEMPT_HISTORY_SCHEMA`, `_SCHEMA_FINGERPRINT`, `_CANONICAL_DDL` and `_INDEXES` byte-for-byte unchanged.
- Do not run the sweep tool on this file: its dry-run reports no change here, and the paragraph being fixed is a factual correction (`REQ-008` does not apply to this row's text).

### Method
- Two docstring sentence rewrites. No executable line changes, no constant value changes, no export changes.

### Details
- The vocabularies are the definitions the store's contract names: the start-state set is what the identity classifier and `resolve_store` reason over, the acquisition set is what the claim path returns, and the terminal set is what the ledger writes; the membership pins in the two test rows read them from here for that reason.
- The DDL's status CHECK constraint names `pending` alongside the three terminal states, which is the source fact behind the reported vocabulary gap: the constraint is not a vocabulary and stays unchanged.
- The file stays at 1.0 line coverage: a docstring-only change removes no executable line and adds none.

## Compatibility considerations
- The only consumers of this module are `scripts/shared/mcp_dedup.py` and `scripts/shared/mcp_dedup_rows.py`, plus `tests/deploy/test_init_db_schema_gate.py`, which imports `_USER_VERSION` directly from this file; none is affected by a docstring change.
- The generated-reference check reads `_USER_VERSION` from this file through the AST, and that contract is unaffected by a comment or docstring change.
- The facade row's removal changes which names the facade lists, not which names this module defines or exports.

## Security considerations
- No behavior change: the state vocabulary values are the wire-visible strings the refusal and replay paths compare, so they are deliberately untouched.

## Rollback considerations
- Restoring the two previous sentences restores the file exactly; nothing else in the Plan depends on the wording.

## Validation plan
- `uv run pytest tests/deploy/test_init_db_schema_gate.py tests/db/test_schema_validation_per_database.py` — passes; `_USER_VERSION` and `_INSTALL_MARKER_NAME` still resolve (`AC-06`).
- `uv run pytest tests/shared/test_mcp_dedup.py tests/shared/test_mcp_dedup_identity.py` — passes; the membership pins read the vocabularies from this module (`AC-05`).
- `uv run python tools/check_docstrings.py` after touching `scripts/` — no new finding.
- `uv run ruff format && uv run ruff check && uv run mypy && uv run lint-imports` — clean.
- `uv run python tools/generate_reference_table.py --check` — no drift (`AC-11`).
- Coverage: this file stays at 1.0.

## Completion criteria
- AC-05: this module stays the definition owner of the three vocabularies, and the membership test reads them from here with a passing result.
- AC-06: the docstring states the size-gate tool's current value and the consumer-based re-export rule.

## Out of Scope
- The facade listing itself (`scripts/shared/mcp_dedup.py`, its own row).
- The membership pins (`tests/shared/test_mcp_dedup.py` and `tests/shared/test_mcp_dedup_identity.py`).
- The `pending` row-state vocabulary gap, recorded as a handoff to the call-state contract owner (`UNK-04`).
- The stale gate claim in `scripts/shared/mcp_dedup_rows.py` and `scripts/shared/mcp_dedup_claim.py`, recorded as handoffs (`REQ-010`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-035508 | 20261211-035508 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261211-035508 | 20261211-035508 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-035508 | 20261211-035508 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-035508 | 20261211-035508 |  |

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
- **Requirement ID**: `REQ-004`, `REQ-007`
- **Source issue**: `issues/done/20261204-102137_shared004_dedup-safety-api-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-165341_shared004_dedup-safety-api-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-012253
- **Related target files**: `scripts/shared/mcp_dedup_schema.py`
