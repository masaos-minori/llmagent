## Goal

- Delete `tools/_mcp_capture_rules.py`, the MCP pattern-constants helper read only by the retired conversion family (Plan REQ-003: remove the four private helper modules).

## Scope
**Release unit**: RU-01

## Assumptions

- Verified at HEAD `d4342e9ef`: imported only by the retired normalizer and the retired shapes module; its own import of `_audit_capture_rules` goes to a module deleted by row 9 in the same commit.
- The only file of this Plan shared with another Frozen Plan is `tools/TOOL_DESCRIPTIONS.md` (row 10): judged compatible with the procaid001 Plan (disjoint rows); recorded in full in the row 10 document.

## Design decisions

- Deletion position: after both its importers (rows 5, 6) and before the base importee `tools/_audit_capture_rules.py` (row 9), per the importer-before-importee order in the Plan Design.

## Alternatives considered

- N/A: a helper of retired tools has no standalone keep rationale (`rules/pipeline.md` "Retiring a tool").

## Implementation
### Target file
`tools/_mcp_capture_rules.py`

### Procedure
- `git rm tools/_mcp_capture_rules.py` inside the single RU-01 commit (row 10's document removes its `tools/TOOL_DESCRIPTIONS.md` row).

### Method
- No cleanup beyond deletion: both importers are deleted in the same commit (rows 5, 6).

### Details
- Imported at `tools/normalize_audit_capture_tests.py:102` and `tools/_mcp_capture_shapes.py:26`; it imports the base module at `tools/_mcp_capture_rules.py:25`. Its docstring names the retired normalizer at line 3.

## Compatibility considerations

- `tools/check_tool_descriptions_sync.py` fails between this deletion and its row removal; run it only after the whole RU-01 commit lands (Plan RU-01 rationale).

## Security considerations

- N/A: deletion of an inert script; no secrets, network, or production access.

## Rollback considerations

- N/A: revert the RU-01 commit.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tools/_mcp_capture_rules.py` | Post-unit check | `uv run python tools/check_tool_descriptions_sync.py` | exit `0` |
| Repository | Static gate | `uv run python tools/run_validation_gates.py drift` | exit `0` |

## Completion criteria

- The file no longer exists; a whole-word search for `_mcp_capture_rules` finds only historical records; the sync check exits `0` after the RU-01 commit.

## Out of Scope

- Removal of this helper's `tools/TOOL_DESCRIPTIONS.md` row (row 10's document). Deletion of its importers and importee (rows 5, 6, 9's documents).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | `git rm tools/_mcp_capture_rules.py` (Procedure) | Completed | — | — | Part of the RU-01 commit |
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
- **Related target files**: `tools/_mcp_capture_rules.py`
