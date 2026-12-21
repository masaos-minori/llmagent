## Goal

- Delete `tools/_mcp_capture_shapes.py`, the MCP capture-shape rewrite helper used only by the retired conversion family (Plan REQ-003: remove the four private helper modules).

## Scope
**Release unit**: RU-01

## Assumptions

- Verified at HEAD `d4342e9ef`: its only importer is the retired normalizer; it imports only retired family modules; no live consumer exists outside the family.
- The only file of this Plan shared with another Frozen Plan is `tools/TOOL_DESCRIPTIONS.md` (row 10): judged compatible with the procaid001 Plan (disjoint rows); recorded in full in the row 10 document.

## Design decisions

- Deletion position: after its importer `tools/normalize_audit_capture_tests.py` (row 5) and before the two modules it imports (rows 7-8), per the importer-before-importee order in the Plan Design.

## Alternatives considered

- N/A: a helper of retired tools has no standalone keep rationale (`rules/pipeline.md` "Retiring a tool").

## Implementation
### Target file
`tools/_mcp_capture_shapes.py`

### Procedure
- `git rm tools/_mcp_capture_shapes.py` inside the single RU-01 commit (row 10's document removes its `tools/TOOL_DESCRIPTIONS.md` row).

### Method
- No cleanup beyond deletion: its only importer is deleted by row 5's document in the same commit.

### Details
- Imported at `tools/normalize_audit_capture_tests.py:103`; its own imports of the retired helpers are at `tools/_mcp_capture_shapes.py:25` (`_audit_capture_views`) and `:26` (`_mcp_capture_rules`). Its docstring names the retired normalizer at line 3.

## Compatibility considerations

- `tools/check_tool_descriptions_sync.py` fails between this deletion and its row removal; run it only after the whole RU-01 commit lands (Plan RU-01 rationale).

## Security considerations

- N/A: deletion of an inert script; no secrets, network, or production access.

## Rollback considerations

- N/A: revert the RU-01 commit.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tools/_mcp_capture_shapes.py` | Post-unit check | `uv run python tools/check_tool_descriptions_sync.py` | exit `0` |
| Repository | Static gate | `uv run python tools/run_validation_gates.py drift` | exit `0` |

## Completion criteria

- The file no longer exists; a whole-word search for `_mcp_capture_shapes` finds only historical records; the sync check exits `0` after the RU-01 commit.

## Out of Scope

- Removal of this helper's `tools/TOOL_DESCRIPTIONS.md` row (row 10's document). Deletion of its importer and its importees (rows 5, 7, 8's documents).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | `git rm tools/_mcp_capture_shapes.py` (Procedure) | Completed | — | — | Part of the RU-01 commit |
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
- **Related target files**: `tools/_mcp_capture_shapes.py`
