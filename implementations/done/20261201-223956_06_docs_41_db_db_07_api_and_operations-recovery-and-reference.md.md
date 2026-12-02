## Goal

State this document's canonical responsibility for recovery procedures, failure classification, and runbooks, reach the store inventory through a link, and name the stores outside the four domains in the recovery-drill coverage (`REQ-003` responsibility statement, `REQ-005` scoped counts, `REQ-010` existing gates only).

## Scope
**Release unit**: N/A: not part of a release unit

- Edit the persistence-domain policy statement (line 83) and the recovery-drill section (section 12).

## Assumptions

- Step 3a verification (2026-12-01): line 83 states per-domain recovery policy and cites ADR-008 Decision Details #20; section 12 confirms the drills cover rag, session, and workflow, and that `eventbus.sqlite` is verified by `python -m eventbus.db_tools verify` (line 180).
- Plan decision D5: the change names the two stores outside the four domains instead of implying domain coverage; the drill coverage itself is not changed.
- This document contains no code-fence spacing defect: lines 150 and 170 are closing fences preceded by content lines, and `tools/check_docs_quality.py` reports no finding, so no formatting edit is made here.

## Design decisions

- The responsibility statement is one sentence naming recovery procedures, failure classification, and runbooks as this document's concern; the inventory facts are reached by link.
- Drill coverage wording distinguishes the drilled domains from the stores outside the domains, per plan decision D5.

## Alternatives considered

N/A: docs-only single-file change; the alternative of restating the inventory here is the condition `REQ-004` forbids.

## Implementation
### Target file
`docs/41_db/db_07_api_and_operations-recovery-and-reference.md`

### Procedure

1. Add the one-sentence canonical-responsibility statement for recovery procedures, failure classification, and runbooks.
2. Replace the store inventory reference in the persistence-domain policy paragraph with a link to `docs/41_db/db_08_active_databases.md`, keeping the scoped count term.
3. In section 12, state that the drill runs the three domain targets and that the stores outside the four domains are handled by their owning service, naming `eventbus.sqlite` and `mcp_dedup.sqlite`.

### Method

- Documentation-only change; `tests/db/test_recovery_drill.py::test_all_domains_drill_passes_and_live_dbs_untouched` must pass unchanged, so the drill command and domain names cannot change.
- The ADR-008 citation at line 83 stays as a link; only the inventory restatement is delegated.

### Details

- The DB Recreation Procedure section (section 11) keeps its per-store steps; only the inventory facts are delegated.

### Verification findings (2026-12-02)

- Premise confirmed against the target file at this pass: the pre-edit section 9.7 stated the recovery policy across
  "all four DB domains" without naming the scope of `platform database` and reached the inventory through no link;
  section 12 stated drill coverage as "each persistence domain" and then named only `eventbus.sqlite` as not drilled,
  which reads as implying the two stores outside the four domains are covered by the drill. Positions recorded at
  procedure generation are pre-change positions; they are replaced by this cycle.
- Assumptions confirmed: section 12 covers the three Agent-side domain targets and `eventbus.sqlite` is verified by
  `python -m eventbus.db_tools verify`; `mdq.sqlite` is not covered by `rotate_all_dbs()` and its recovery is the
  operator archive plus re-index (this document's own section 11), and `mcp_dedup.sqlite` is resolved by the shared MCP
  dispatcher. The added coverage sentence names both stores outside the four domains, per Plan decision D5, and does
  not change the drill command or the domain names, so the drill test is unaffected.
- The ADR-008 citation at line 83 stays as a link; only the count statement was scoped and the inventory restatement
  delegated. No five-attribute detail is restated here (`AC-004`): the document keeps its per-store recovery facts in
  sections 9.7 and 11, which are this document's own concern, not inventory attributes.
- Fence-spacing claim: confirmed absent at source. Lines 150 and 170 are closing fences preceded by content lines;
  `check_docs_quality.py` reports no finding, so no formatting edit was made, as the procedure recorded.
- Gate results as expected and reported, not passed silently: `check_docs_structure.py` passes at 30263 bytes within
  the default ceiling (no size exception recorded for this file), `check_docs_consistency.py --domain db`,
  `check_canonical_document_prose.py`, `check_db_separation.py`, `check_metadata_field_policy.py`,
  `check_docs_quality.py`, `check_docs_japanese.py`, `check_workitem_structure.py --archived-status`,
  `run_validation_gates.py`, and `run_validation_gates.py drift` pass. `check_docs_content_policy.py --strict` reports
  one warning in `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`, a file this procedure does not change, outside its
  scope. Coverage gate: N/A — documentation-only cycle, no test step.
  `tests/db/test_recovery_drill.py` passes unchanged (18 passed), including
  `test_all_domains_drill_passes_and_live_dbs_untouched`; no test file was added.
- Term-search record for this row (`REQ-010`; line numbers are pre-edit positions):

  | Term | File | Line | Decision |
  |---|---|---|---|
  | `all four DB domains` | `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | 83 | Scoped with the term `platform database` as `db_08` defines it; no unscoped occurrence remains |
  | inventory restatement | `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | 83 | Replaced by the link to `db_08` |
  | drill coverage | `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | 164 | Names the three drilled Agent-side domain targets and the stores outside the four domains (`mdq.sqlite`, `mcp_dedup.sqlite`), handled by their owning service; the drill command and domain names are unchanged |
  | responsibility statement | `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | 83 (section 9.7 head) | Added at the head of section 9.7, naming this document's own concern only |
  | code-fence spacing defect | `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | 150, 170 | Confirmed absent at source; no edit |

## Compatibility considerations

N/A: no test asserts this document's wording beyond the drill behavior it describes.

## Security considerations

N/A: no runtime, permission, or data-handling behavior changes.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_structure.py docs/41_db/db_07_api_and_operations-recovery-and-reference.md` — no findings; internal links resolve.
- `uv run python tools/check_docs_consistency.py --domain db` — no claim conflict against `scripts/` and config.
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_metadata_field_policy.py` — no findings.
- `uv run pytest tests/db/test_recovery_drill.py` — pass unchanged.
- `uv run python tools/run_validation_gates.py` and `uv run python tools/run_validation_gates.py drift` — pass.

## Completion criteria

- The document carries its responsibility statement and reaches the inventory by link (`AC-003`).
- No five-attribute detail is restated here (`AC-004`).
- Its count statements name their scope and the drill coverage names the stores outside the domains (`AC-005`).

## Out of Scope

- The fence-spacing claim the Issue suspected, which does not exist at source; the drill harness code; new tests; the Agent persistence refocus (`dbdocs002`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-093928 | 20261202-093928 | responsibility statement at the head of section 9.7, the inventory restatement replaced by the link to db_08, the four-domain count statement scoped, and section 12 drill coverage names the three drilled targets plus the stores outside the four domains; drill command and domain names unchanged |
| 2 | Run the documentation checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261202-093928 | 20261202-093928 | named checkers pass at 30263 bytes within the default ceiling; the one content-policy warning is in a file outside this row's scope; test_recovery_drill.py passes unchanged (18 passed); fence-spacing claim confirmed absent at source; coverage gate N/A |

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
- **Requirement ID**: `REQ-003` (responsibility statement), `REQ-005` (scoped counts), `REQ-010` (existing gates only)
- **Source issue**: `issues/done/20261201-173301_dbdocs001_db-canonical-responsibility-model.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-192410_dbdocs001_db-canonical-responsibility-model.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-223956
- **Related target files**: `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
