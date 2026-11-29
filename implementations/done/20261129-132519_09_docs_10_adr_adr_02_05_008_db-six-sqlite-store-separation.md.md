## Goal
- Update the ADR-008 INV-20 to INV-23 status prose at `:361` so the EventBus `events.jsonl` absence is implemented-evidence-backed and only the Agent-memory half stays open under `SHARED-003` (REQ-004; AC-4).

## Scope
**Release unit**: N/A: not part of a release unit
- Verification-prose edit landing with procedures 06-08, 10, 11-15 after the `jsonl-removal` tests pass (Plan Step 3).

## Assumptions
- Only the Verification bullet at `:361` carries the `EVENTBUS-001` citation in this ADR (grep re-verified 2026-11-29); no Known Deviations bullet in this file names the ID.
- No decision text changes: the invariant statements and Decision Details stay byte-identical for `tools/check_adr_invariant_matrix.py`.

## Design decisions
- INV-22 becomes Partial inside the prose ("INV-22 is Partial") and the bullet's opening list becomes "INV-20, INV-21 and INV-23 are Not verified", mirroring how the same bullet already singles out INV-19 as Partial.

## Alternatives considered
- Rewriting the whole bullet: rejected — the INV-19 Partial sentence and the Agent-memory expected-evidence sentence stay correct as-is.

## Compatibility considerations
- `tools/check_known_deviation_sync.py` must see no `EVENTBUS-001` citation after the edit; `SHARED-003` stays cited and resolves against its live governance entry.

## Security considerations
- N/A: documentation edit.

## Rollback considerations
- N/A: revert the commit.

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
### Procedure
1. In the bullet at `:361`, change the opening "INV-20 to INV-23 are Not verified" to "INV-20, INV-21 and INV-23 are Not verified".
2. Replace the sentence pair about INV-22 ("INV-22 covers two absences whose approval and implementation states differ and are tracked separately: ... stays Not verified (open under EVENTBUS-001).") with: "INV-22 is Partial: the Agent Memory JSONL absence is approved by the ADR-008 memory-model decision and stays Not verified (open under SHARED-003), and the EventBus `events.jsonl` absence rests on ADR-006 INV-18 and is verified by `tests/eventbus/test_eventbus_publish.py::test_publish_creates_no_events_jsonl`, `tests/eventbus/test_eventbus_publish_contract.py::TestPublishContract::test_publish_creates_no_events_jsonl`, and the repository scan `tests/tools/test_no_eventbus_jsonl_paths.py::test_no_eventbus_jsonl_write_or_read_path`."
3. Keep the Expected-evidence sentence (Repository Context / Episodic Memory / memory JSONL scan), the Cadence sentence, and the INV-19 Partial sentence unchanged.
4. Add one row to the `### Automated Tests` table (heading `:325`), after the last row: `| No EventBus JSONL path exists: a repository scan of `scripts/`, `deploy/`, `tools/`, and `config/` finds no `events.jsonl` write or read path; the Agent memory half of this invariant is Not verified (SHARED-003) | INV-22 (the EventBus half) | Static check | No | `tests/tools/test_no_eventbus_jsonl_paths.py::test_no_eventbus_jsonl_write_or_read_path` |` (discovered dependency: `tools/check_adr_invariant_matrix.py` rule 4 reports an index row that cites test files when no ADR body Automated Tests row names that invariant with a test citation; the new index row at `adr_01_index.md:222` cites the scan test, so the body row is mandatory).
### Method
- Sentence-level edits in one verification bullet; no table or decision-text changes.
### Details
- After the edit, `grep -n "EVENTBUS-001" docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` returns nothing.

## Validation plan
| Check | Command | Expected |
|---|---|---|
| ADR structure | `uv run python tools/check_adr_structure.py` | Exit 0 |
| Invariant matrix | `uv run python tools/check_adr_invariant_matrix.py` | Exit 0 |
| Known-deviation sync | `uv run python tools/check_known_deviation_sync.py` | Exit 0 |

## Completion criteria
- AC-4: the prose names the EventBus half as evidence-backed, names only `SHARED-003` as open, and no `EVENTBUS-001` citation remains in the file.

## Out of Scope
- The `SHARED-003` Agent-memory implementation (issue adrr010) and the INV-19 `mdq.sqlite` coverage gap.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the sentence edits per Implementation > Procedure | Completed | 2026-11-29 | 2026-11-29 | Only after procedures 01-05 are implemented and their tests pass |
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
- **Requirement ID**: `REQ-004` (ADR-008 status prose updated)
- **Source issue**: issues/20261125-103311_adrr005_eventbus-jsonl-removal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-183615_adrr005_eventbus-jsonl-removal.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-132519
- **Related target files**: `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`