## Goal

- Delete `tools/rename_audit_slot_tests.py`, the test-side slot-rename tool of the closed audit conversion pass (Plan REQ-002: remove the five public audit conversion tools).

## Scope
**Release unit**: RU-01

## Assumptions

- Verified at HEAD `d4342e9ef`: invoked only by the retired driver; no test file names it (whole-word search over `tests/` found nothing); no live consumer exists under `scripts/`, `skills/`, `rules/`, `prompts/`, or `docs/`.
- The only file of this Plan shared with another Frozen Plan is `tools/TOOL_DESCRIPTIONS.md` (row 10): judged compatible with the procaid001 Plan (disjoint rows); recorded in full in the row 10 document.

## Design decisions

- Retire rather than keep: the slot rename it performs is already applied in the test files; the tool only served the closed pass (Plan REQ-001).

## Alternatives considered

- N/A: no keep proposal exists; the maintainer statement approved the nine-file retirement.

## Implementation
### Target file
`tools/rename_audit_slot_tests.py`

### Procedure
- `git rm tools/rename_audit_slot_tests.py` inside the single RU-01 commit (row 10's document removes its `tools/TOOL_DESCRIPTIONS.md` row).

### Method
- No cleanup beyond deletion: it imports nothing from `tools/` and is invoked only as a driver subprocess.

### Details
- Invoked by the driver at `tools/apply_audit_test_conversion_loop.py:73`. The test-side rename it performed (`audit_logger` to `audit_client`) is already committed in the test files; deleting the tool does not affect them.

## Compatibility considerations

- `tools/check_tool_descriptions_sync.py` fails between this deletion and its row removal; run it only after the whole RU-01 commit lands (Plan RU-01 rationale).

## Security considerations

- N/A: deletion of an inert script; no secrets, network, or production access.

## Rollback considerations

- N/A: revert the RU-01 commit.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tools/rename_audit_slot_tests.py` | Post-unit check | `uv run python tools/check_tool_descriptions_sync.py` | exit `0` |
| Repository | Static gate | `uv run python tools/run_validation_gates.py drift` | exit `0` |

## Completion criteria

- The file no longer exists; a whole-word search for `rename_audit_slot_tests` finds only historical records; the sync check exits `0` after the RU-01 commit.

## Out of Scope

- Removal of this tool's `tools/TOOL_DESCRIPTIONS.md` row (row 10's document). The already-converted test files (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | `git rm tools/rename_audit_slot_tests.py` (Procedure) | Completed | — | — | Part of the RU-01 commit |
| 2 | Run the Validation plan checks after the RU-01 unit commit completes | Completed | — | — |  |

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
- **Requirement ID**: REQ-002 (remove the five public audit conversion tools)
- **Source issue**: issues/20261220-122354_auditret001_audit-tools-retire.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-072800_auditret001_audit-tools-retire.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-111251
- **Related target files**: `tools/rename_audit_slot_tests.py`
