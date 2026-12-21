## Goal

- Delete `tools/apply_audit_hand_decisions.py`, the decisions-JSON applier of the closed audit conversion cycle (Plan REQ-002: remove the five public audit conversion tools).

## Scope
**Release unit**: RU-01

## Assumptions

- Verified at HEAD `d4342e9ef`: this tool is invoked only by the retired driver and named only in the retired family's docstrings; no live consumer exists under `scripts/`, `tests/`, `skills/`, `rules/`, `prompts/`, or `docs/`.
- The only file of this Plan shared with another Frozen Plan is `tools/TOOL_DESCRIPTIONS.md` (row 10): judged compatible with the procaid001 Plan (disjoint rows); recorded in full in the row 10 document.

## Design decisions

- Retire rather than keep: the decisions JSON is cycle-specific state the maintainer closed (Plan REQ-001); the tool has no general use.

## Alternatives considered

- Keep it for a future decisions pass: rejected — no future cycle exists (maintainer statement, Plan REQ-001).

## Implementation
### Target file
`tools/apply_audit_hand_decisions.py`

### Procedure
- `git rm tools/apply_audit_hand_decisions.py` inside the single RU-01 commit (row 10's document removes its `tools/TOOL_DESCRIPTIONS.md` row).

### Method
- No cleanup beyond deletion: its only caller is the driver subprocess invocation, and its decisions-JSON default lives in the system temporary directory `/tmp/opencode`, outside the repository.

### Details
- Invoked by the driver at `tools/apply_audit_test_conversion_loop.py:94`; named by the retired `tools/write_audit_hand_decisions.py:4` docstring, which is deleted by row 3's document.

## Compatibility considerations

- `tools/check_tool_descriptions_sync.py` fails between this deletion and its row removal; run it only after the whole RU-01 commit lands (Plan RU-01 rationale).

## Security considerations

- N/A: deletion of an inert script; the decisions JSON it reads is cycle-local state under the system temporary directory.

## Rollback considerations

- N/A: revert the RU-01 commit.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tools/apply_audit_hand_decisions.py` | Post-unit check | `uv run python tools/check_tool_descriptions_sync.py` | exit `0` |
| Repository | Static gate | `uv run python tools/run_validation_gates.py drift` | exit `0` |

## Completion criteria

- The file no longer exists; a whole-word search for `apply_audit_hand_decisions` finds only historical records; the sync check exits `0` after the RU-01 commit.

## Out of Scope

- Removal of this tool's `tools/TOOL_DESCRIPTIONS.md` row (row 10's document). The decisions JSON files in `/tmp/opencode` (not repository state).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | `git rm tools/apply_audit_hand_decisions.py` (Procedure) | Completed | — | — | Part of the RU-01 commit |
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
- **Related target files**: `tools/apply_audit_hand_decisions.py`
