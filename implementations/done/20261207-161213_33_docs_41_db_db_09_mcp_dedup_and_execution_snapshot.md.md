## Goal
State what `result_code` carries on a completed row and on a failed row, so the column's documented meaning matches the value the ledger writes (REQ-012, REQ-014).

## Scope
**Release unit**: N/A: not part of a release unit

One source Markdown document, the one that owns the result-metadata column semantics. Documentation-only; no generated block in this file (`grep -c generated` = 0).

## Assumptions
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` reports Migration Notes content found in an active section (`migration_notes_in_active`).
- The Result storage and redaction section is `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:260-274` (the plan cites 261-271); the `replay_unavailable` bullet at `:269` states that `result_code` is the error class, which is the sentence this row replaces.
- The five columns, their nullability, and the four `result_class` values are not redefined: the plan changes what value is stored, not the storage classification, so the `replay_unavailable` class stays as the failed-row class (plan row 11).
- No DDL change and no schema fingerprint change: the column already exists, and `tools/check_db_schema_consistency.py` is not triggered by this row, while `tests/shared/test_mcp_dedup_identity.py` pins the column inventory and must pass unchanged.
- The write path is `scripts/shared/mcp_dedup_ledger.py`: `record_completed()` does not write `result_code` today (`:54-85`, the UPDATE at `:76-82` omits the column), and `record_failed()` writes the exception class name (`:100-140`); the documented value is what plan row 11 implements.
- The `result_code` value on the failed row is a code from the closed vocabulary, so the vocabulary is referenced, not restated (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, plan row 30), whose source is `scripts/shared/error_codes.py` that `scripts/audit_store/events.py` derives (plan amendment row 35).
- Finding (needs the owner's decision, recorded as 不明): `docs/22_mcp/mcp_02_01_endpoints-and-transport.md:122` states that the value recorded for a failed call is the error class, and `:135` states that no result fact beyond the error class can be reported for `replay_unavailable`. After this row the stored value is a code on the failed row and the outcome on a completed row, so those two lines contradict this document unless the owner adds them to plan row 31's scope. This document cannot be made consistent with the endpoints document by this row alone; `check_docs_consistency.py --domain db` does not read the mcp document.

## Design decisions
- Describe the column by what it records in each terminal state, so the reader does not have to know which ledger function wrote the row.
- Keep the "columns record facts only" sentence (`docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:272-273`), because the value change does not alter the replay decision.
- State the failed-row value as a code from the closed registry, which is the boundary the plan's AC-5 protects, rather than as "the error class".

## Alternatives considered
- Document the column as carrying either a class name or a code: rejected, because the plan's rule is one closed vocabulary for the stored value, and a two-value description would keep the current behavior legal.

## Implementation
### Target file
`docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`
### Procedure
1. Result storage and redaction (`docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:260-274`): state that `result_code` carries the write outcome on a completed row and the code on a failed row, and that both values are members of the closed vocabularies, whose source is `scripts/shared/error_codes.py` as recorded by the audit document (REQ-012, AC-10).
2. Replace the `replay_unavailable` sentence at `:269` so the failed-row value is read as a vocabulary code rather than an implementation class name (AC-5).
3. Keep the nullability and terminal-finalization statements (`:262-264`), the `result_class` values at `:266-268` unchanged, and the facts-only sentence (`:272-273`) unchanged, and add no DDL or fingerprint statement; the fourth class bullet at `:269` is the sentence step 2 rewrites.

### Method
Source Markdown edits in an existing document; no generated block, no hand-edited generated table, no new document, so `check_docs_structure.py` size, H1, Front Matter, and Keywords rules apply to the existing file.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- The pointer to `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` at `:274` stays as it is.
- The document stays in English per `rules/skill-runtime.md` Output language.

### Companion test files
N/A: documentation-only row.

## Compatibility considerations
- `scripts/shared/mcp_dedup_ledger.py` (plan row 11) must write the documented values at the same release unit, otherwise the document asserts a value the store does not persist.
- `tests/shared/test_mcp_dedup.py` (plan row 25) and `tests/mcp_servers/test_call_state_api.py` (plan row 26) assert the same values from the storage and API layers, so the three must agree on one rule.
- `tests/shared/test_mcp_dedup_identity.py` pins the column inventory; it must pass unchanged, which is the check that proves no DDL drift.

## Security considerations
- A closed-vocabulary value in a persisted column is what keeps implementation detail and secrets out of the record a later reconciliation reads (AC-5, AC-10).

## Rollback considerations
N/A: revert the commit; the document and the ledger row of the same plan must roll back together.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain db`.
- `uv run python tools/detect_stale_references.py` for this document, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_japanese.py`.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The document states `result_code` as the write outcome on a completed row and a registry code on a failed row, with no DDL or fingerprint change, and the facts-only rule is unchanged (REQ-012, REQ-014, AC-10, AC-12).
- No generated block is hand-edited and the documentation gates pass.

## Out of Scope
- The write path in `scripts/shared/mcp_dedup_ledger.py` (plan row 11).
- The reported value through the control API (plan rows 11, 26).
- The `CONTROL_ERROR_CODES` vocabulary, which this plan does not change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-09 | 2026-12-09 | Step 3b citations verified against the file before the change (section :260-274, nullability :262-264, `result_class` values :266-268 with the replaced bullet at :269, facts-only :272-273, pointer :274). Implemented: the bullet reads the failed-row value as the code reported for the failure, and a new sentence after the class list states the value in each terminal state, the `NULL` case for a completed row with no classified outcome, and the link to the vocabulary document, so the vocabulary is referenced and not restated. The sentence also states that the store binds the value it is given, which is the fact recorded in procedure 26's notes (`record_failed()` performs no membership check), so the closed-set refusal belongs to the audit record. Nullability, terminal finalization, the three unchanged class bullets, and the facts-only sentence were left as they were; no DDL or fingerprint statement was added. Requirement and AC markers are kept only in this row's Notes because `config/doc_quality_rules.json` `history_marker_in_active_doc` reports `REQ-\d{3}` in an active document. Not covered by `docs/00_index.md` task-scope mapping; the plan authorizes this row, so it executed with the mapping gap recorded. The contradiction with `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` recorded as 不明 is closed: procedure 31 ran before this row in the same batch, so the two documents now read the failed-call value as a code from the closed vocabulary. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Documentation-only row, no test. The documented values were read against the asserted ones: `uv run pytest tests/shared/test_mcp_dedup.py tests/shared/test_mcp_dedup_identity.py tests/mcp_servers/test_call_state_api.py -q` passes, 136 tests, and `test_mcp_dedup_identity.py` is the pin that proves no column-inventory drift. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-09 | 2026-12-09 | The four documentation checkers pass, plus `detect_stale_references.py`, `generate_reference_table.py --check` (no generated block in this document), `check_docs_japanese.py`, and `run_validation_gates.py` with `git add -N`. No new symbols are cited, so `mark_procedure_new_symbols.py` was not needed. No test suite run: this row is not part of a release unit and changes no runtime behavior. The one `detect_stale_references.py` finding (`source_missing: /opt/llm/db`) is a false positive present on the pre-change file as well. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This row is itself the documentation change. The reported value through the control API and the write path are out of scope (plan rows 11, 26), so this row states only the column's meaning per terminal state; the vocabulary definition stays in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, and `check_docs_consistency.py --domain db` reads the cross-document link added here. |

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
- **Requirement ID**: REQ-012, REQ-014
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`
