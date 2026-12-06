## Goal

Restate the no-auto-retry rule against the decided set.

## Scope
**Release unit**: F documentation

Phase 7 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 25): Modify: restate the no-auto-retry rule for `outcome_unknown` against the extended set.

## Assumptions

- Line 78 states the rule today for two values only; the membership is unchanged by the recorded decision (UNK-02, closed 2026-12-04), so the restatement names the set as decided.
- Correction (re-measured 2026-12-06, HEAD `7df285b9c3aa`): line 78 is correct, but the two values it names are `accepted_unconfirmed` and `outcome_unknown`. `accepted_unconfirmed` is the cicd dispatch state from `scripts/mcp_servers/cicd/cicd_models.py` line 327 and is not a member of `WriteOutcome`, so it is not part of `NO_AUTO_RETRY_OUTCOMES`. Restating against the decided set must add `applied_audit_failed` and keep `accepted_unconfirmed` as the per-server state, not replace it; otherwise the doc loses a true statement about the polling outcome.
- Correction (verified 2026-12-06): `NO_AUTO_RETRY_OUTCOMES` in `scripts/shared/write_outcome.py` is `{outcome_unknown, applied_audit_failed}`, which matches the Procedure. `reconciliation_required` and `replay_unavailable` are dedup states, not members of this set, so the line does not name them.
- Correction (verified 2026-12-06): the rule's single source is `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` "Write outcomes" (line 119), which already states the no-auto-retry rule for `outcome_unknown` and carries the outcome table; the line 78 restatement is a link to that section rather than a re-listing. `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` is in the DB design task scope per `docs/00_index.md` and is not cited by this doc, so no `db_08` or `db_09` citation is added.
- Correction (verified 2026-12-06): the link uses this doc's existing cross-doc form, a bare filename in the same directory as at line 21, not a `./` prefix.

## Design decisions

- The per-server decision recorded on 2026-11-27 applies to the legacy JSON-lines path and is superseded once the consumer writes through the client; Plan `auditsql003` records that supersession in the audit doc.

## Alternatives considered

N/A: the rule as stated cannot name a set the decision changed.

## Implementation
### Target file
`docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`

### Procedure
Restate the rule against `{outcome_unknown, applied_audit_failed}`.

### Method
Keep the per-server decision note; state the set through the shared definition.

### Details
Lightweight docs row.



## Compatibility considerations

Other MCP docs reference the audit doc for the rule.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` after `git add -N` for new docs.
- `uv run pytest tests/docs/test_db_ownership_boundaries.py -q`.

## Completion criteria

The doc states the rule against the decided set.

## Out of Scope

The supersession record owned by Plan `auditsql003` row 57.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-182154 | 20261206-182154 | Documentation-only cycle. Changed file: docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md (Retry bullet). The rule is stated by link to mcp_02_03, which owns it per docs/00_index.md task scope; no db_08/db_09 citation added. |
| 2 | Update the documentation text per Procedure | Completed | 20261206-182154 | 20261206-182154 | accepted_unconfirmed kept as the per-server polling state, not a NO_AUTO_RETRY_OUTCOMES member. No per-server decision note exists in the doc, so nothing was carried; the existing per-server decision sentence (automatic retry stays disabled) is preserved. |
| 3 | Run the docs gate (`uv run python tools/run_validation_gates.py`) | Completed | 20261206-182154 | 20261206-182154 | Docs gates pass; tests/docs/test_db_ownership_boundaries.py 6/6 pass. Full suite deferred to the single end-of-batch run for unit F. |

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
- **Requirement ID**: REQ-003, REQ-012; AC-4, AC-8
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`
