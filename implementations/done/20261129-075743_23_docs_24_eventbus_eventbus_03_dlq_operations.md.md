## Goal

Rewrite the two "not yet implemented (EVENTBUS-002)" clauses in the DLQ operations document to
the implemented 410 `replay_position_expired` contract (REQ-003; AC-3, and REQ-006; AC-6).

## Scope
**Release unit**: N/A: documentation row for the retention-core unit

- Updates `docs/24_eventbus/eventbus_03_dlq_operations.md` (Plan row 23).

## Assumptions

- Documents 06-07 (replay and subscribe floor enforcement) and document 20 (issue closure) land
  before this edit (Plan phases 3 and 7).
- The document already states the correct contract and only carries the "not yet implemented"
  qualifier, so no contract text has to be authored here.

## Design decisions

- Keep the existing resume-position rule and error-behavior table layout; only the status
  qualifier changes, so the DLQ document keeps pointing at `eventbus_11_replay_endpoint.md` for
  the endpoint-level contract.

## Alternatives considered

- N/A: single documentation target with two existing statements to bring current.

## Implementation
### Target file
`docs/24_eventbus/eventbus_03_dlq_operations.md`

### Procedure

- Resume-position rule (`:78`): delete the sentence "The retention floor and this check are not
  yet implemented (EVENTBUS-002)"; keep the 410 `replay_position_expired` rule, the no-offset-
  advanced guarantee, and the ADR-006 INV-20 citation with its cross-references.
- Error-behavior table row (`:179`): change "410 `replay_position_expired`, no offset advanced
  (not yet implemented, EVENTBUS-002)" to "410 `replay_position_expired`, no offset advanced".

### Method

- Two in-place edits; keep the table row's column structure.

### Details

- Both statements must keep pointing to `eventbus_05_dlq_offsets_and_delivery_semantics.md` and
  `eventbus_11_replay_endpoint.md` rather than restating the floor computation.

## Compatibility considerations

- `EVENTBUS-001` clauses elsewhere in this file (DLQ file handling) belong to Plan adrr005 and
  must not be touched here (Plan Assumptions overlap note).

## Security considerations

- N/A: documentation.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_quality.py`
- `uv run python tools/check_docs_structure.py docs/24_eventbus/eventbus_03_dlq_operations.md`
- `uv run python tools/check_docs_content_policy.py`
- `uv run python tools/check_docs_consistency.py --domain eventbus`

## Completion criteria

- AC-3 and AC-6: the DLQ document presents the 410 resume rejection as implemented behavior with
  no `EVENTBUS-002` qualifier on the two clauses this Plan implements.

## Out of Scope

- The endpoint contract text (documents 13-14) and the offset-semantics statements (document 24).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-112145 | 20261129-112145 | Implemented and validated 2026-11-29: docs quality/consistency gates pass. |
| 2 | Run the documentation checkers named in Validation plan (`rules/tool-gates.md`) | Completed | 20261129-112145 | 20261129-112145 | Implemented and validated 2026-11-29: docs quality/consistency gates pass. |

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
- **Requirement ID**: `REQ-003` (persist and enforce the replay floor), `REQ-006` (close `EVENTBUS-002`)
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `docs/24_eventbus/eventbus_03_dlq_operations.md`
