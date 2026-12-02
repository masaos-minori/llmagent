## Goal

Add one `audit.sqlite` store section to the canonical inventory with the five per-store attributes plus its role and status lines, and change the scoped inventory count to seven stores (REQ-005, canonical inventory entry).

## Scope
**Release unit**: N/A: not part of a release unit (Phase 2 validates alone)

## Assumptions

- The five attributes are Owner, Config source, Schema authority, Lifecycle, and recovery classification, and the two axes (persistence role, operational status) are already defined in this document; only one new section is added, with no new inventory statement elsewhere.
- The inventory records facts only; the decision text stays in row 3's ADR and row 5's architecture document and is reached by link.
- The permission sentence in this section uses the convention form resolved for UNK-01 (option b); the availability behavior links to row 3's ADR and is not restated.

## Design decisions

- The role line is authoritative system of record; the status line names the operational status the inventory's own vocabulary defines, without inventing a new status value.
- `audit.sqlite` is a platform-domain store without a `DbConfig` path key, so the `platform database` scope sentence stays qualified as the four path-key stores; the scoped count of seven is the system-wide inventory count.

## Alternatives considered

N/A: restating the inventory elsewhere is prohibited by this document's own single-owner rule (Plan Decision 2).

## Implementation
### Target file
`docs/41_db/db_08_active_databases.md`

### Procedure
- Add one `## audit.sqlite` section with the five attributes plus role and status lines, and a link to `docs/41_db/db_10_audit_store.md` (new) for the operator resolution runbook.
- Change the scoped inventory count in the `Classification` section from six stores to seven stores.

### Method
Direct section addition in the existing vocabulary; no rewording of other store sections.

### Details
- Owner: the single Audit Writer process. Config source: the Audit Writer's own configuration file, stated by link per row 7. Schema authority: the audit DDL authority owned by row 5's document. Lifecycle and recovery classification: per the links to row 1's matrix and row 5's document.
- Do not add a path-key claim; `audit.sqlite` has no `DbConfig` path key.

## Compatibility considerations

N/A: documentation only.

## Security considerations

N/A: no permission or authentication decision is stated here; it is row 3's ADR.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Docs consistency for the db domain, including the count claim | `uv run python tools/check_docs_consistency.py --domain db` | No finding; the seven-store count is consistent with the qualified `platform database` scope |
| Docs structure and quality | `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_japanese.py` | No finding |
| Canonical source registry | `uv run python tools/check_canonical_source_registry.py` | No finding |
| Inventory-name assertion | `uv run pytest tests/deploy/test_init_db_schema_gate.py` | Pass; the document name is unchanged |

## Completion criteria

The inventory has exactly one `audit.sqlite` section with all five attributes plus role and status, the scoped count reads seven stores, the permission wording matches the resolved UNK-01 form, and the validation plan reports no findings.

## Out of Scope

- Any store inventory statement in other documents; the `registry/component_mandatoriness.yaml` row; any code or configuration change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261202-233900 | Files: docs/41_db/db_08_active_databases.md. New audit.sqlite section placed after eventbus.sqlite (platform-domain order) with the five attributes plus Role, Status, and the UNK-01 option-b permission sentence; the scoped inventory count in Classification now reads seven stores. Status uses the inventory vocabulary value "unavailable database" because no implementation exists yet. Also updated the front matter related entries and the Related ADRs display title for ADR-008 (six -> seven, as decided in row 1), and the Keywords list. |
| 3 | Run the validation sequence (`rules/toolchain.md`) plus the db-domain checkers | Completed | 20261202-233910 | 20261202-234020 | All validation-plan checks pass: check_docs_consistency --domain db, check_docs_structure (docs/41_db glob), check_docs_quality, check_docs_japanese, check_canonical_source_registry, and tests/deploy/test_init_db_schema_gate.py (10 passed). run_validation_gates.py passes. Coverage gate N/A: documentation-only change; replaced by run_validation_gates.py (no Step 4 row in this procedure). Order deviation: executed after rows 3, 5, and 1 so the links to ADR-018, db_10, and ADR-008 resolve at validation time. |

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
- **Requirement ID**: `REQ-005` (canonical inventory entry)
- **Source issue**: `issues/20261201-182226_auditsql001_audit-domain-writer-boundary.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-210050_auditsql001_audit-domain-writer-boundary.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-213851
- **Related target files**: `docs/41_db/db_08_active_databases.md`
