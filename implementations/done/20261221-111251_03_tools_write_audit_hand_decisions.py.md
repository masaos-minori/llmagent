## Goal

- Delete `tools/write_audit_hand_decisions.py`, the decisions-JSON recorder of the closed audit conversion cycle (Plan REQ-002: remove the five public audit conversion tools).

## Scope
**Release unit**: RU-01

## Assumptions

- Verified at HEAD `d4342e9ef`: consumer-scan candidates for this seed are its own docstring usage lines (`tools/write_audit_hand_decisions.py:17`) and a driver comment (`tools/apply_audit_test_conversion_loop.py:80`); no live consumer exists under `scripts/`, `tests/`, `skills/`, `rules/`, `prompts/`, or `docs/`.
- The only file of this Plan shared with another Frozen Plan is `tools/TOOL_DESCRIPTIONS.md` (row 10): judged compatible with the procaid001 Plan (disjoint rows); recorded in full in the row 10 document.

## Design decisions

- Retire rather than keep: it records cycle-specific hand decisions with no consumer once the cycle is closed (Plan REQ-001).

## Alternatives considered

- N/A: no keep proposal exists; the maintainer statement approved the nine-file retirement.

## Implementation
### Target file
`tools/write_audit_hand_decisions.py`

### Procedure
- `git rm tools/write_audit_hand_decisions.py` inside the single RU-01 commit (row 10's document removes its `tools/TOOL_DESCRIPTIONS.md` row).

### Method
- No cleanup beyond deletion: it imports nothing from `tools/` and nothing under `tools/` imports it.

### Details
- Its snapshot and decisions-JSON defaults live under the system temporary directory `/tmp/opencode`, outside the repository; deleting the script leaves no repository state to clean.

## Compatibility considerations

- `tools/check_tool_descriptions_sync.py` fails between this deletion and its row removal; run it only after the whole RU-01 commit lands (Plan RU-01 rationale).

## Security considerations

- N/A: deletion of an inert script; no secrets, network, or production access.

## Rollback considerations

- N/A: revert the RU-01 commit.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tools/write_audit_hand_decisions.py` | Post-unit check | `uv run python tools/check_tool_descriptions_sync.py` | exit `0` |
| Repository | Static gate | `uv run python tools/run_validation_gates.py drift` | exit `0` |

## Completion criteria

- The file no longer exists; a whole-word search for `write_audit_hand_decisions` finds only historical records; the sync check exits `0` after the RU-01 commit.

## Out of Scope

- Removal of this tool's `tools/TOOL_DESCRIPTIONS.md` row (row 10's document). Snapshot and decisions JSON files in `/tmp/opencode`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | `git rm tools/write_audit_hand_decisions.py` (Procedure) | Completed | — | — | Part of the RU-01 commit |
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
- **Related target files**: `tools/write_audit_hand_decisions.py`
