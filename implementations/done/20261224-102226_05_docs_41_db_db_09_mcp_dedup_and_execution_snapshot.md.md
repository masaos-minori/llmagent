## Goal
State the replay-safety criterion for a replayable declaration (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit
- The retry-class mapping paragraph (near line 228).

## Assumptions
- The paragraph is current-specification text; the sentence added states a rule, not history.

- The Plan `adrrev001` is Frozen at evidence revision 89741823f; unchanged files were not re-verified (check_evidence_freshness exit 0).

## Design decisions
- Add one sentence after the `safe_read_retry` sentence.

## Alternatives considered
- A degraded-path-only exclusion in `dispatch.py`: rejected in the Plan (second authority; healthy-path replay remains).

## Implementation
### Target file
`docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`

### Procedure
- Insert: a tool may declare a replayable `retry_policy` only when re-running the same call has no additional effect or is rejected by the tool itself; an edit whose replacement can match again, such as an anchor-preserving insertion, does not qualify.

### Method
- Edit the paragraph; keep the surrounding sentences unchanged.

### Details
- No line numbers, dates, or tool counts.

## Compatibility considerations
- Wire schema and healthy single-call behavior are unchanged; only replay of an interrupted or degraded `edit_file` call changes.

## Security considerations
N/A: no input handling, authentication, or secret change.

## Rollback considerations
- Revert the commit; the declaration returns to its previous value.

## Validation plan
- `uv run python tools/check_docs_structure.py "docs/**/*.md"` and `uv run python tools/run_validation_gates.py`

## Completion criteria
- The sentence exists and the documentation checkers pass.

## Out of Scope
- The dedup state tables and any ADR text.

- Dedup key, TTL, healthy-path acquisition semantics, other tools' classification, and any ADR-004 text change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 2026-12-24 | 2026-12-24 |  |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261224-095249_adrrev001_dedup-edit-fail-closed.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-095814_adrrev001_dedup-edit-fail-closed.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-102226
- **Related target files**: `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`
