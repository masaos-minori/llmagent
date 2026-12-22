## Goal

Record the ordering decision outside the code: one sentence in the startup-modes page stating that the posture gate runs before the dedup store bootstrap, so a refused posture leaves no store state (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The production move lands first (document 01, same pass, earlier `seq`); this sentence documents the state the code reaches after documents 01-02.
- UNK-01 proceeds with the gate-first route, so the sentence states the rule rather than an accepted side effect (the docs-record override route in UNK-01 is not chosen).
- `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:84-110` stays accurate without edit: classification and `lost` semantics are unchanged (Plan Documentation Impact).

## Design decisions

- Placement: the posture-status paragraph of `docs/22_mcp/mcp_02_02_startup-modes-and-health.md:124` (the generic posture section that already holds the mcpstartrev001 once-per-process sentence; the `:73` paragraph is RAG-pipeline readiness text) gains the sentence at its end — the same paragraph the Plan's Repository Evidence cites as lacking any ordering statement (checked in Step 2).
- Wording names the consequence, not the mechanism: the gate runs before the store bootstrap in `run_http`, so a refused posture creates no store file, installation marker, or WAL state.

## Alternatives considered
N/A: creating a new ADR was rejected in the Plan (Documentation Impact) — ADR-004 remains the normative authority for posture handling.

## Implementation
### Target file
`docs/22_mcp/mcp_02_02_startup-modes-and-health.md`

### Procedure
Append one sentence to the existing gate paragraph.

### Method
- Add one sentence at the end of the paragraph at `docs/22_mcp/mcp_02_02_startup-modes-and-health.md:124`: the posture gate runs before the dedup store bootstrap in `run_http`, so a startup refused by the posture leaves no store file, installation marker, or WAL state behind (REQ-005).

### Details
- No other docs page states the bootstrap order (Plan Documentation Impact), so no cross-page edit is needed; `mcp_06_01`'s config-isolation enforcement sentence (`docs/22_mcp/mcp_06_01_configuration-file-inventory.md:27`) describes a different guard and stays unchanged.

## Compatibility considerations

- Plan 001's procedure adds the once-per-process gate sentence to this page at `docs/22_mcp/mcp_02_02_startup-modes-and-health.md:124` (different paragraph, different sentence) — compatible per the recorded overlap judgment; this sentence must not restate the gate-count claim.
- No test pins this page's wording (Plan Repository Evidence, checked in Step 2), so the sentence is validated by the docs gates only.

## Security considerations
N/A: documentation wording only; no secrets or paths are introduced (the sentence names file states, not paths).

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `git add -N docs/22_mcp/mcp_02_02_startup-modes-and-health.md && uv run python tools/run_validation_gates.py` (fast mode) — static docs checks clean (Plan Validation plan row 4).

## Completion criteria

- AC-5 holds: the page carries the ordering sentence, and it matches the final code order produced by document 01.

## Out of Scope

- The production move and comment/docstring rewrite (document 01) and the tests (document 02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-162743 | 20261222-162743 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-162743 | 20261222-162743 | Docs gates only check_docs_consistency --domain mcp pass; sentence placed at the generic posture paragraph (:124) |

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
- **Requirement ID**: REQ-005 (the ordering decision is recorded in the docs page)
- **Source issue**: `issues/done/20261221-035104_mcpstartrev003_store-init-before-gate.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-135607_mcpstartrev003_store-init-before-gate.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-105859
- **Related target files**: `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`
