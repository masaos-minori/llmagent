## Goal

- Remove the `n_messages=9` kwarg from the `SessionRestoreResult` construction at tests/agent/commands/test_agent_cmd_session.py:390-392 - the field deletion breaks this site with an unexpected-keyword error unless updated in the same commit (verification's omission finding; REQ-003).

## Scope

**Release unit**: field deletions with their construction and test sites

## Assumptions

- Verified at HEAD 146f02001 (1729 lines): the construction `SessionRestoreResult(session_id=7, n_messages=9, fetched=9, synthesized=2, dropped=1, restored=10)` spans :390-392; 84 collected (re-measured).
- Sequencing (Plan Depends on): the sessrev004 procedures land first - their DTO fixture conversions around :400 are adjacent hunks; this Plan's edit stays byte-identical to its pin after they land (UNK-01 re-read).
- Commit order is the Plan's Release units: commit 1 (phases 1-2) deletes both fields with their construction sites and all five test sites as one atomic unit - a deleted dataclass field with a surviving construction kwarg is a TypeError at test time; commit 2 (phases 3-4) is the docs prose edit plus the regeneration check, closed by the gates.
- Verified at HEAD 146f02001 during revalidation: `SessionRestoreResult` field at scripts/agent/services/models.py:138 with the docstring sentence at :133-134; construction at scripts/agent/services/session_restore.py:249 (fetched at :250); snapshot field `correlation_id` at scripts/agent/services/session_transition.py:63 and its `_capture()` assignment at :75; the agent_14 rows sit at :215/:246 (shifted from the plan's :214/:245 by predecessor index regeneration); the REQ-006 export-collision citations were corrected (cli_view.py has no write_file - the seam is scripts/agent/services/io_ports.py:18 and scripts/agent/commands/output_port.py:99/:229); 31/19/84 = 134 collected re-measured.

## Design decisions

- Same-commit necessity: this is the construction site the Issue's target list omitted; without it Release unit 1 cannot be atomic (Release units Reason).

## Alternatives considered

- Leave the kwarg and let mypy catch it (rejected - it is a runtime TypeError in the pinned suite, not just a static error).

## Implementation

### Target file
`tests/agent/commands/test_agent_cmd_session.py`

### Procedure

1. In commit 1 (Plan phase 2): delete the `n_messages=9` token from :391; the remaining construction args and every assertion in the test stay byte-identical.
2. Run `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q`: 84 collected, identical outcomes.

### Method

- One kwarg token deleted.

### Details

- The Plan touches no import or patch line in this file - the 003/009/011 patch-repoint rows are untouched (Assumptions step 8b).

## Compatibility considerations

- Test-only; collections identical (84/84).

## Security considerations

- Test-only.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- `rg -n "n_messages" tests/agent/commands/test_agent_cmd_session.py`: no match (AC-3).
- 84 collected, identical outcomes (AC-3, AC-6).

## Completion criteria

- The commands-side construction matches the trimmed DTO in the same commit (REQ-003; AC-3).

## Out of Scope

- the DTO field itself (sibling procedure 01) and the restore-test assertions (sibling procedure 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the n_messages=9 kwarg at :391 | Pending | — | — | REQ-003; commit 1; Plan step 2 |
| 2 | Run the commands suite at 84 collected green | Pending | — | — | AC-3, AC-6 |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/done/20261214-111832_sessrev008_drop-unread-dto-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-193953_sessrev008_drop-unread-dto-fields.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-075313
- **Related target files**: `tests/agent/commands/test_agent_cmd_session.py`
