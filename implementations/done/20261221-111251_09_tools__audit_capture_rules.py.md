## Goal

- Delete `tools/_audit_capture_rules.py`, the base pattern-constants module imported by the other three helpers (Plan REQ-003: remove the four private helper modules; last importee, deleted last).

## Scope
**Release unit**: RU-01

## Assumptions

- Verified at HEAD `d4342e9ef`: imported only by the three retired helpers and the retired normalizer; it imports nothing from `tools/`, so deleting it after every other family member leaves no dangling import.
- The only file of this Plan shared with another Frozen Plan is `tools/TOOL_DESCRIPTIONS.md` (row 10): judged compatible with the procaid001 Plan (disjoint rows); recorded in full in the row 10 document.

## Design decisions

- Deletion position: last of the nine (row 9), because it is the base importee of `tools/_audit_capture_views.py`, `tools/_mcp_capture_rules.py`, and `tools/_mcp_capture_shapes.py` (Plan Design dependency graphing).

## Alternatives considered

- N/A: a base module of retired tools has no standalone keep rationale (`rules/pipeline.md` "Retiring a tool").

## Implementation
### Target file
`tools/_audit_capture_rules.py`

### Procedure
- `git rm tools/_audit_capture_rules.py` inside the single RU-01 commit, after the deletions of rows 1-8 (row 10's document removes its `tools/TOOL_DESCRIPTIONS.md` row).

### Method
- No cleanup beyond deletion: all importers are deleted in the same commit (rows 5-8).

### Details
- Imported at `tools/normalize_audit_capture_tests.py:49`, `tools/_mcp_capture_rules.py:25`, and `tools/_audit_capture_views.py:15`.

## Compatibility considerations

- `tools/check_tool_descriptions_sync.py` fails between this deletion and its row removal; run it only after the whole RU-01 commit lands (Plan RU-01 rationale).

## Security considerations

- N/A: deletion of an inert script; no secrets, network, or production access.

## Rollback considerations

- N/A: revert the RU-01 commit.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tools/_audit_capture_rules.py` | Post-unit check | `uv run python tools/check_tool_descriptions_sync.py` | exit `0` |
| Repository | Static gate | `uv run python tools/run_validation_gates.py drift` | exit `0` |

## Completion criteria

- The file no longer exists; a whole-word search for `_audit_capture_rules` finds only historical records; the sync check exits `0` after the RU-01 commit.

## Out of Scope

- Removal of this helper's `tools/TOOL_DESCRIPTIONS.md` row (row 10's document). Deletion of its importers (rows 5-8's documents).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | `git rm tools/_audit_capture_rules.py` (Procedure) | Completed | — | — | Part of the RU-01 commit, after rows 1-8 |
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
- **Requirement ID**: REQ-003 (remove the four private helper modules)
- **Source issue**: issues/20261220-122354_auditret001_audit-tools-retire.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-072800_auditret001_audit-tools-retire.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-111251
- **Related target files**: `tools/_audit_capture_rules.py`
