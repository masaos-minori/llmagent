## Goal

Make this document the single maintained source of the SQLite-store inventory and its five per-store attributes, define the classification vocabulary once, and fix the two ADR-008 heading-name citations it carries (`REQ-001` inventory ownership, `REQ-002` controlled vocabulary, `REQ-006` role term for `mcp_dedup.sqlite`, `REQ-007` future-store rule, `REQ-009` citation accuracy, `REQ-010` verification through the existing gates).

## Scope
**Release unit**: N/A: not part of a release unit

- Add the inventory-ownership statement, the `Classification` section (new), and the role and status line per store.
- Unify the DDL label to `Schema authority` and correct the two ADR-008 heading-name citations.

## Assumptions

- Plan decision D1: no Canonical Source Registry row is added, so the ownership statement is worded as inventory ownership, not as a canonical-source claim for a claim type. `tools/check_canonical_document_prose.py` must report no finding for the new wording (Plan UNK-02).
- Plan decision D2: `mcp_dedup.sqlite` keeps ADR-008's role term; the operational-state aspect is expressed on the status axis, not by reclassifying the role.
- Plan decision D3: role axis — authoritative system of record, derived store, operational state store, disposable cache; status axis — active database, configured database, optional database, unavailable database; `platform database` keeps its meaning, scoped to the four DB-layer platform databases.
- Step 3a verification (2026-12-01): the two citations at lines 63 and 88 name a heading that does not exist in ADR-008; the actual heading is "Stores Outside the Four Platform Domains". Line 72's `PRAGMA user_version = 2` matches `scripts/shared/mcp_dedup_schema.py` and stays unchanged.
- The file name must stay `docs/41_db/db_08_active_databases.md`: `tests/deploy/test_init_db_schema_gate.py` asserts the literal path string in `deploy/init_db.sh` stderr.

## Design decisions

- The ownership statement is placed in the opening section, before the store sections, so the `Classification` section can define the axes once and each store section can state its role and status.
- Each store section keeps its existing five attribute lines and gains role and status; the attribute text is not re-derived here, only labeled.

## Alternatives considered

N/A: this row is the canonical model itself; the alternatives (per-document inventories, one mixed classification axis) are the condition the Plan's Problem section reports.

## Implementation
### Target file
`docs/41_db/db_08_active_databases.md`

### Procedure

1. Restate the opening paragraph so the document says it maintains the inventory and the five attributes for each store and that the other inspected documents reach them by link.
2. Add a `Classification` section defining the role axis, the status axis, and the scope of `platform database`, and state the future-store rule: a future approved domain adds one section here and no new inventory elsewhere.
3. Add a role line and a status line to each of the six store sections.
4. Rename the `Schema source` label of the `eventbus.sqlite` section to `Schema authority`.
5. Replace the two ADR-008 heading-name citations with the actual heading name, "Stores Outside the Four Platform Domains".
6. Qualify the `mcp_dedup.sqlite` section's description with the operational-status and reconciliation-evidence attributes that lines 56-65 already record.

### Method

- Documentation-only change: no code, schema, configuration, or runtime behavior change is permitted.
- Wording must stay non-normative for claim types (Plan decision D1), so it cannot read as a canonical-source claim for a claim type.
- Links to ADR-008 use the existing relative path `../10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`; only the heading name inside the citation changes.

### Details

- Front matter `related:` list is unchanged unless the new `Classification` section requires a link that `tools/check_docs_structure.py` reports.
- The term-search record for this row (term, file, line, decision) is attached to the change, per `REQ-010`.

### Verification findings (2026-12-02)

- Premise confirmed against the target file at this pass: the pre-edit positions read as recorded — the opening
  paragraph stated the inventory without naming the five attributes, `eventbus.sqlite` used the `Schema source`
  label, lines 63 and 88 cited "Derived Stores Outside the Four Domains" while ADR-008's heading is
  "Stores Outside the Four Platform Domains", and the identity-stamp line stated `PRAGMA user_version = 2`, which
  matches `scripts/shared/mcp_dedup_schema.py` (`_USER_VERSION = 2`) and was kept unchanged. Positions recorded at
  procedure generation are pre-change positions; the changed passages are replaced by this cycle.
- Role assignments use the controlled vocabulary and match ADR-008's Recovery Policy Matrix `System of record` row
  and the `Stores Outside the Four Platform Domains` section: authoritative system of record for the four platform
  stores, derived store for `mdq.sqlite`, disposable cache for `mcp_dedup.sqlite` (Plan decision D2), qualified on
  its role line with the operational-state and reconciliation-evidence attributes its own section records. The ADR
  was not edited.
- Status assignments: active database for the five stores whose configuration key is set in the current config
  files (`config/agent.toml`, `config/eventbus.toml`, `config/mdq_mcp_server.toml`, and the ten `[dedup]` tables in
  `config/*_mcp_server.toml`, one shared store); optional database for `workflow.sqlite`, whose path key is an
  optional key of `config/agent.toml` with a code-level default as its own Config source line states.
  `configured database` and `unavailable database` define the status axis but are not applied to any store at this
  pass; the definitions are vocabulary, not claims about a store.
- Recovery classification: the attribute is named in the ownership statement and is carried per store by the existing
  `Rebuild` lines for `mdq.sqlite` and `mcp_dedup.sqlite`; for the four platform stores it is reached through the
  existing links to `db_06`, `db_07`, and ADR-008. No per-store recovery line was added, because the procedure's
  Design decisions state that attribute text is not re-derived here, only labeled, and re-deriving it would copy the
  normative ADR-008 matrix into a per-area document.
- Gate results as expected and reported, not passed silently: `check_docs_structure.py` passes at 9807 bytes within
  the default ceiling, so no size exception was re-recorded; `check_canonical_document_prose.py` reports no finding
  for the ownership wording, which resolves Plan UNK-02; `check_docs_consistency.py --domain db`,
  `check_db_separation.py`, `check_metadata_field_policy.py`, `check_docs_quality.py`, `check_docs_japanese.py`,
  `check_workitem_structure.py --archived-status`, `run_validation_gates.py`, and `run_validation_gates.py drift`
  pass. `check_docs_content_policy.py --strict` reports one warning in `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`,
  a file this procedure does not change, outside its scope. Coverage gate: N/A — documentation-only cycle, no test step.
  `tests/deploy/test_init_db_schema_gate.py` passes unchanged (9 passed) and the pinned inventory path string still
  resolves; no test file was added and no code, schema, or configuration file was changed.
- Term-search record for this row (`REQ-010`; line numbers are pre-edit positions):

  | Term | File | Line | Decision |
  |---|---|---|---|
  | `Schema source` | `docs/41_db/db_08_active_databases.md` | 53 | Unified to `Schema authority`; no occurrence remains |
  | `Derived Stores Outside the Four Domains` | `docs/41_db/db_08_active_databases.md` | 63, 88 | Corrected to ADR-008's actual heading, "Stores Outside the Four Platform Domains"; no occurrence remains |
  | `PRAGMA user_version` | `docs/41_db/db_08_active_databases.md` | 72 | Kept unchanged; the stated value matches `scripts/shared/mcp_dedup_schema.py` |
  | count statement | `docs/41_db/db_08_active_databases.md` | 20, 24 | The rewritten paragraph names the scope of `platform database` and the six-store inventory; the `[dedup]` count already named its scope (ten per-server tables, one shared store) |
  | `disposable cache` | `docs/41_db/db_08_active_databases.md` | 87 | Qualified with the operational-status and reconciliation-evidence attributes |

- Structural note: the `Classification` section is placed after the three introductory paragraphs so the ownership
  statement, the backup and recovery link paragraph, and the ownership-and-WAL statement stay together before the
  vocabulary; the front matter `related:` list is unchanged and the structure checker reports no finding for it.

## Compatibility considerations

N/A: the document is read by people and by the documentation gates only; `tests/deploy/test_init_db_schema_gate.py` asserts the path string, not the wording, and is run unchanged.

## Security considerations

N/A: no runtime, permission, or data-handling behavior changes.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_structure.py docs/41_db/db_08_active_databases.md` — no findings, internal links and anchors resolve.
- `uv run python tools/check_canonical_document_prose.py` — no finding for the ownership wording (Plan UNK-02).
- `uv run python tools/check_docs_consistency.py --domain db` — no claim conflict against `scripts/` and config.
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_metadata_field_policy.py` — no findings.
- `uv run pytest tests/deploy/test_init_db_schema_gate.py` — pass unchanged; the inventory path string still appears in stderr.
- `uv run python tools/run_validation_gates.py` and `uv run python tools/run_validation_gates.py drift` — pass.

## Completion criteria

- The document states that it maintains the inventory and the five attributes, and uses `Schema authority` for every store (`AC-001`).
- The role axis, the status axis, and the scope of `platform database` are defined once here (`AC-002`).
- Every count statement in this document names its scope (`AC-005`), and the future-store rule is stated (`AC-007`).
- Both ADR-008 citations name a heading that exists in ADR-008 (`AC-004`).
- The identity-stamp value is stated only in this document (`AC-006`).

## Out of Scope

- `audit.sqlite` implementation or its ADR; adding a Canonical Source Registry row; hand-editing generated guard blocks; the Agent persistence refocus (`dbdocs002`); new consistency tests; any code, schema, or configuration change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-092900 | 20261202-092900 | ownership statement, Classification section, role and status lines for the six stores, Schema authority label, and the two corrected ADR-008 heading citations; see Verification findings |
| 2 | Run the documentation checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261202-092900 | 20261202-092900 | named checkers pass; check_canonical_document_prose.py reports no finding for the ownership wording (Plan UNK-02 resolved); the one content-policy warning is in a file outside this row's scope; coverage gate N/A; the pinned inventory path test passes unchanged |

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
- **Requirement ID**: `REQ-001` (inventory ownership and one DDL label), `REQ-002` (controlled vocabulary), `REQ-006` (role term for `mcp_dedup.sqlite`), `REQ-007` (future-store rule), `REQ-009` (ADR-008 heading citations), `REQ-010` (existing gates only)
- **Source issue**: `issues/done/20261201-173301_dbdocs001_db-canonical-responsibility-model.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-192410_dbdocs001_db-canonical-responsibility-model.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-223956
- **Related target files**: `docs/41_db/db_08_active_databases.md`
