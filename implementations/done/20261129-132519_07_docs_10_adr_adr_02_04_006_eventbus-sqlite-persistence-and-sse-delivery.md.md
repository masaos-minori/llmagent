## Goal
- Register the INV-18 closing evidence in ADR-006: mark INV-18 verified with the new tests, add the no-JSONL tests to the Automated Tests table, and remove the `EVENTBUS-001` Known Deviations line (REQ-004; AC-4).

## Scope
**Release unit**: N/A: not part of a release unit
- Evidence-only edit landing with procedure 06 and procedures 08-10, 11-15 after the `jsonl-removal` tests pass (Plan Step 3).

## Assumptions
- Removing the only Known Deviations bullet at `:321` leaves the section empty; the governance rule a resolved deviation is deleted, not marked Resolved, is the executed adrr004 precedent (`implementations/done/20261129-075743_17_docs_10_adr_adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md.md`, GV-022 via `tools/check_known_deviation_sync.py`). If a checker rejects an empty Known Deviations section, report the finding rather than inventing placeholder text.
- The invariant statement at `:214` and the Approval Record at `:360` stay byte-identical: `tools/check_adr_invariant_matrix.py` compares the invariant wording against `adr_01_index` and the manifest.

## Design decisions
- The Automated Tests row lists all three new tests (two publish-path tests plus the repository scan) so the table alone carries the full evidence set the index and manifest cite.

## Alternatives considered
- Mark INV-18 "Partial" pending the Agent-memory half: rejected — ADR-006 INV-18 covers only the EventBus; the Agent-memory half belongs to ADR-008 INV-22 (procedure 09).

## Compatibility considerations
- `tools/check_adr_reference.py` and the reference-table generator validate ADR citations; the new test node IDs must match the tests created by procedures 01, 04, and 05 exactly.

## Security considerations
- N/A: documentation edit.

## Rollback considerations
- N/A: revert the commit.

## Implementation
### Target file
`docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`
### Procedure
1. Automated Tests table (heading at `:258`; columns `Test | Verifies | Type | Blocking | Implementation`): append one row after the table's last row: `| A successful publish creates no `events.jsonl` file | INV-18 | Integration | Yes | `tests/eventbus/test_eventbus_publish.py::test_publish_creates_no_events_jsonl`, `tests/eventbus/test_eventbus_publish_contract.py::TestPublishContract::test_publish_creates_no_events_jsonl`, `tests/tools/test_no_eventbus_jsonl_paths.py::test_no_eventbus_jsonl_write_or_read_path` |`.
2. In the verification bullet at `:305`, replace only the first sentence (from "INV-18 remains Not verified" through "...`scripts/eventbus/publish_route.py`.") with: "INV-18 is verified: the two `test_publish_creates_no_events_jsonl` tests prove a successful publish creates no `events.jsonl`, and `tests/tools/test_no_eventbus_jsonl_paths.py::test_no_eventbus_jsonl_write_or_read_path` scans `scripts/`, `deploy/`, `tools/`, and `config/` for EventBus JSONL paths". Keep the rest of the bullet (INV-19 to INV-22, Cadence, INV-17) byte-identical.
3. In Known Deviations, delete the whole `EVENTBUS-001` bullet at `:321`.
### Method
- Sentence-level and bullet-level edits; invariant wording, Decision Details, and Approval Record untouched.
### Details
- After the edit, `grep -n "EVENTBUS-001" docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` returns nothing.

## Validation plan
| Check | Command | Expected |
|---|---|---|
| ADR structure | `uv run python tools/check_adr_structure.py` | Exit 0 |
| Invariant matrix | `uv run python tools/check_adr_invariant_matrix.py` | Exit 0 |
| ADR references | `uv run python tools/check_adr_reference.py` | Exit 0 |
| Known-deviation sync | `uv run python tools/check_known_deviation_sync.py` | Exit 0 |

## Completion criteria
- AC-4: the ADR shows INV-18 verified with the new test paths, the Automated Tests table contains the no-JSONL row, and no `EVENTBUS-001` citation remains in the file.

## Out of Scope
- The index and manifest rows (procedures 08, 10) and the ADR-008 prose (procedure 09).
- Any change to INV-17 status or other invariants.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the three edits per Implementation > Procedure | Completed | 2026-11-29 | 2026-11-29 | Only after procedures 01-05 are implemented and their tests pass |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-11-29 | 2026-11-29 |  |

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
- **Requirement ID**: `REQ-004` (ADR evidence updated)
- **Source issue**: issues/20261125-103311_adrr005_eventbus-jsonl-removal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-183615_adrr005_eventbus-jsonl-removal.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-132519
- **Related target files**: `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`