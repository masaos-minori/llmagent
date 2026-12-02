# Implementation Procedure: docs/24_eventbus/eventbus_10_health_endpoint.md

## Goal
- Add `latest_available_seq` to the pinned `retention` snapshot key list, keeping the empty-snapshot sentence unchanged (REQ-002 reporting surface, REQ-005 pin update).

## Scope
**Release unit**: read-path change and its generated reference outputs

## Assumptions
- Evidence taken from the Plan's recorded revision `f7f7fcce38266111dfb769029b691db3ca98057f`; `check_evidence_freshness.py` reports this file unchanged since that revision. Line 102 was read again here and lists exactly six keys.
- This document names `scripts/eventbus/health_route.py` as the owner of the `retention` snapshot schema, so the pin must match the implementation in procedure 02; the key list is the only contract text this Plan changes.
- The empty-when-retention-disabled or read-failed sentence stays word-for-word unchanged.
- The file is 10388 B, under `MAX_SIZE` 32768 B, so no size exception is needed.

## Design decisions
- The key is listed in the same order the implementation builds the dictionary, with `latest_available_seq` next to `earliest_available_seq`, so a reader can match the sentence against the code without reordering either one.
- No other sentence in the document changes: the reported-snapshot statement, the signals table, and the stated gap (no age criterion) stay as recorded.

## Alternatives considered
N/A: documentation-only change, no design alternative.

## Implementation
### Target file
`docs/24_eventbus/eventbus_10_health_endpoint.md`

### Procedure
- Insert `latest_available_seq` into the key list in the `retention` object sentence at `docs/24_eventbus/eventbus_10_health_endpoint.md:102`.

### Method
- Edit only the key list inside the existing sentence; do not restate the bounds semantics here, because the bounds claim is owned by `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` and by procedure 07's document.

### Details
- Keep the English, the semicolon-clause structure, and the existing `Related Documents` front matter unchanged (`rules/skill-runtime.md` Output language; `tools/check_docs_structure.py` checks front matter and Keywords).

## Compatibility considerations
- `tools/check_docs_consistency.py --domain eventbus` cross-checks symbol and config-key references against `scripts/`, so this row must be run after procedure 01 and procedure 02, otherwise the reference has no implementation behind it.
- `tests/eventbus/test_eventbus_health.py` (companion of procedure 02) is the test that pins the populated snapshot; the pinned key count in this sentence and the test assertion must agree.

## Security considerations
N/A: documentation text.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py docs/24_eventbus/eventbus_10_health_endpoint.md` — passes, file stays under `MAX_SIZE` (AC-005).
- `uv run python tools/check_docs_consistency.py --domain eventbus` — no drift between the pinned key list and `scripts/eventbus/health_route.py`.

## Completion criteria
- The pinned key list names seven keys including `latest_available_seq`, and the implementation adds exactly that key (AC-002, AC-005).

## Out of Scope
- The HTTP 410 response body (Plan row 7's document pins it as exactly three keys; UNK-04).
- The stated gap paragraph about unmeasured directory and audit-log sizes: not a closed claim, not changed here.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `latest_available_seq` to the pinned key list at line 102 | Completed | 20261203-003600 | 20261203-003700 | Plan Phase 3; REQ-002, REQ-005; run after procedures 01 and 02; Files: docs/24_eventbus/eventbus_10_health_endpoint.md; key list gains latest_available_seq next to the floor; the reported-snapshot sentence, signals table, and stated gap unchanged |
| 2 | Run the documentation checkers (`check_docs_structure.py`, `check_docs_consistency.py --domain eventbus`) | Completed | 20261203-003600 | 20261203-003755 | rules/tool-gates.md rows for docs and domain checks; check_docs_structure.py all checks passed; check_docs_consistency.py --domain eventbus reports no issues |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no standalone Unknown or Risk issue file is filed | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (report the bound through the `/health` retention snapshot), `REQ-005` (update the pins this Plan changes)
- **Source issue**: `issues/20261127-085932_amem004_eventbus-retention-registry.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-215952_amem004_eventbus-retention-registry.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-223503
- **Related target files**: `docs/24_eventbus/eventbus_10_health_endpoint.md`
