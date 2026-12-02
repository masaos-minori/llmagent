## Goal

Align the one inspected classification-term occurrence in this document with the canonical vocabulary defined by `docs/41_db/db_08_active_databases.md`, and add the link to that inventory (`REQ-002` controlled vocabulary, `REQ-003` per-document responsibility statement, `REQ-006` role term, `REQ-010` existing gates only).

## Scope
**Release unit**: N/A: not part of a release unit

- Edit the `eventbus.sqlite` schema section (line 58), the only occurrence of the affected terms in this document.

## Assumptions

- Step 3a verification (2026-12-01): line 58 is the only `Schema source` occurrence in this document; the other one is in `docs/41_db/db_08_active_databases.md` line 53, which is that row's own change.
- The Plan restricts this row to inspected occurrences that need the same term, so no other section is edited.

## Design decisions

- Only the label and the role term change; the normative content of ADR-008 INV-04 is reached by the existing citation, not restated.

## Alternatives considered

N/A: docs-only single-occurrence change.

## Implementation
### Target file
`docs/41_db/db_02_architecture_and_schema-schema-reference.md`

### Procedure

1. Change `Schema source` to `Schema authority` in the `eventbus.sqlite` section.
2. Keep the role statement in the canonical role-term form (authoritative system of record for Event, Offset, Delivery, and DLQ state).
3. Add the link to `docs/41_db/db_08_active_databases.md` for the inventory facts, and state this document's responsibility for schema and table reference in one sentence.

### Method

- Documentation-only change; `scripts/eventbus/schema.sql` stays named as the DDL definition, so `tools/check_db_separation.py` and the Canonical Source Registry entry for the `database-schema` claim type are unaffected.

### Details

- Front matter `related:` is unchanged unless the internal-link check reports a gap.

### Verification findings (2026-12-02)

- Premise confirmed against the target file at this pass: line 58 (section `7a. eventbus.sqlite Schema`) is the only
  occurrence of `Schema source` in this document; the other occurrence was in `docs/41_db/db_08_active_databases.md`,
  which the inventory row's procedure changed. Both now read `Schema authority`, so the label is uniform for the
  stores of the DB chapter. Positions recorded at procedure generation are pre-change positions.
- The role statement was put in the canonical role-term form, `an authoritative system of record for Event, Offset,
  Delivery, and DLQ state`, which matches ADR-008's Recovery Policy Matrix `System of record` row for
  `eventbus.sqlite` and the vocabulary `db_08` defines; ADR-008 INV-04 is still reached through the existing citation
  and was not restated.
- Placement note: the responsibility sentence is inside section `7a`, because the Plan restricts this row to the
  inspected occurrence and no other section of this document may be edited. The link to `db_08` is the internal link
  the internal-link check resolves; the front matter `related:` list is unchanged and the structure checker reports
  no gap.
- Gate results as expected and reported, not passed silently: `check_docs_structure.py` passes at 8989 bytes within
  the default ceiling (no size exception recorded for this file), `check_docs_consistency.py --domain db`,
  `check_db_separation.py`, `check_canonical_document_prose.py`, `check_metadata_field_policy.py`,
  `check_docs_quality.py`, `check_docs_japanese.py`, `check_workitem_structure.py --archived-status`,
  `run_validation_gates.py`, and `run_validation_gates.py drift` pass. `check_docs_content_policy.py --strict` reports
  one warning in `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`, a file this procedure does not change, outside its
  scope. Coverage gate: N/A — documentation-only cycle, no test step.
  `tests/tools/test_check_db_separation.py` passes unchanged (22 passed); `scripts/eventbus/schema.sql` is still named
  as the DDL definition, so the Canonical Source Registry entry for the `database-schema` claim type is unaffected.
- Term-search record for this row (`REQ-010`; line numbers are pre-edit positions):

  | Term | File | Line | Decision |
  |---|---|---|---|
  | `Schema source` | `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | 58 | Changed to `Schema authority`; no occurrence remains in this document |
  | role term (`system of record`) | `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | 58 | Put in the canonical form, `authoritative system of record` |
  | responsibility statement and link to the canonical inventory | `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | 58 | Added inside the inspected occurrence, since no other section is in scope |

## Compatibility considerations

N/A: `tests/tools/test_check_db_separation.py::test_mdq_store_registered_in_ownership_inventory` pins the ownership inventory in code, not in this document, and is run unchanged.

## Security considerations

N/A: no runtime, permission, or data-handling behavior changes.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_structure.py docs/41_db/db_02_architecture_and_schema-schema-reference.md` — no findings; internal links resolve.
- `uv run python tools/check_docs_consistency.py --domain db` — no claim conflict against `scripts/` and config.
- `uv run python tools/check_db_separation.py` — pass (no schema or path change).
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_metadata_field_policy.py` — no findings.
- `uv run pytest tests/tools/test_check_db_separation.py` — pass unchanged.
- `uv run python tools/run_validation_gates.py` and `uv run python tools/run_validation_gates.py drift` — pass.

## Completion criteria

- The inspected occurrence uses the canonical label and role term (`AC-004`).
- The document carries its responsibility statement and reaches the inventory by link (`AC-003`).
- No five-attribute detail is restated here (`AC-004`).

## Out of Scope

- Any other section of this document; the Canonical Source Registry; new tests; the Agent persistence refocus (`dbdocs002`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-093305 | 20261202-093305 | line 58 only; Schema source -> Schema authority, role term in canonical form, responsibility sentence and link to db_08 added inside the inspected occurrence; no other section edited |
| 2 | Run the documentation checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261202-093305 | 20261202-093305 | named checkers pass at 8989 bytes within the default ceiling; the one content-policy warning is in a file outside this row's scope; test_check_db_separation.py passes unchanged (22 passed); coverage gate N/A |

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
- **Requirement ID**: `REQ-002` (controlled vocabulary), `REQ-003` (responsibility statement), `REQ-006` (role term), `REQ-010` (existing gates only)
- **Source issue**: `issues/done/20261201-173301_dbdocs001_db-canonical-responsibility-model.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-192410_dbdocs001_db-canonical-responsibility-model.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-223956
- **Related target files**: `docs/41_db/db_02_architecture_and_schema-schema-reference.md`
