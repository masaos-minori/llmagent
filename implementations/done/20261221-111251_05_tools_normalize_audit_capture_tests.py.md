## Goal

- Delete `tools/normalize_audit_capture_tests.py`, the mechanical conversion rules tool of the closed audit conversion pass (Plan REQ-002: remove the five public audit conversion tools).

## Scope
**Release unit**: RU-01

## Assumptions

- Verified at HEAD `d4342e9ef`: invoked only by the retired driver; its four helper imports are retired by rows 6-9 of the same Plan; no live consumer exists under `scripts/`, `tests/`, `skills/`, `rules/`, `prompts/`, or `docs/`.
- The only file of this Plan shared with another Frozen Plan is `tools/TOOL_DESCRIPTIONS.md` (row 10): judged compatible with the procaid001 Plan (disjoint rows); recorded in full in the row 10 document.

## Design decisions

- Retire rather than keep: the conversion pass it mechanizes is closed (Plan REQ-001); its rules have no consumer once the pass ends.
- Deletion position: importer-before-importee order (Plan Design) places this file after the driver rows and before the four helper rows, since it imports all four.

## Alternatives considered

- Keep it with the helpers for a future normalization: rejected — no future cycle exists (maintainer statement, Plan REQ-001).

## Implementation
### Target file
`tools/normalize_audit_capture_tests.py`

### Procedure
- `git rm tools/normalize_audit_capture_tests.py` inside the single RU-01 commit (row 10's document removes its `tools/TOOL_DESCRIPTIONS.md` row).

### Method
- No cleanup beyond deletion: nothing outside the retired family imports it; the helper modules it imports are deleted in the same commit (rows 6-9).

### Details
- Invoked by the driver at `tools/apply_audit_test_conversion_loop.py:74` and `:110`. Its helper imports are at `tools/normalize_audit_capture_tests.py:49` (`_audit_capture_rules`), `:88` (`_audit_capture_views`), `:102` (`_mcp_capture_rules`), and `:103` (`_mcp_capture_shapes`).

## Compatibility considerations

- `tools/check_tool_descriptions_sync.py` fails between this deletion and its row removal; run it only after the whole RU-01 commit lands (Plan RU-01 rationale).

## Security considerations

- N/A: deletion of an inert script; no secrets, network, or production access.

## Rollback considerations

- N/A: revert the RU-01 commit.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tools/normalize_audit_capture_tests.py` | Post-unit check | `uv run python tools/check_tool_descriptions_sync.py` | exit `0` |
| Repository | Static gate | `uv run python tools/run_validation_gates.py drift` | exit `0` |

## Completion criteria

- The file no longer exists; a whole-word search for `normalize_audit_capture_tests` finds only historical records and the retired helpers' own docstrings (deleted in the same commit); the sync check exits `0` after the RU-01 commit.

## Out of Scope

- Removal of this tool's `tools/TOOL_DESCRIPTIONS.md` row (row 10's document). Deletion of the four helpers (rows 6-9's documents). The converted test files (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | `git rm tools/normalize_audit_capture_tests.py` (Procedure) | Completed | — | — | Part of the RU-01 commit |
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
- **Related target files**: `tools/normalize_audit_capture_tests.py`
