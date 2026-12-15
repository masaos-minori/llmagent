## Goal

- Drop "correlation id," from the snapshot prose list in docs/23_agent/agent_04_01_state-and-persistence-state-model.md:44 so the sentence reads "id, generation, history, undo boundary, and statistics" - matching what the snapshot actually carries after the deletion (REQ-004).

## Scope

**Release unit**: docs and index

## Assumptions

- Verified at HEAD 146f02001 (196 lines): :44 is the single snapshot-prose sentence listing "id, generation, history, undo boundary, correlation id, and statistics"; it is the only documentation row citing the removed field (verification resolved the Issue's Unresolved Question).
- Sequencing: the same section carries the sessrev006/007/010/011 sentences (adjacent additions in other sentences - disjoint spans; Plan Assumptions step 8b).
- Commit order is the Plan's Release units: commit 1 (phases 1-2) deletes both fields with their construction sites and all five test sites as one atomic unit - a deleted dataclass field with a surviving construction kwarg is a TypeError at test time; commit 2 (phases 3-4) is the docs prose edit plus the regeneration check, closed by the gates.
- Verified at HEAD 146f02001 during revalidation: `SessionRestoreResult` field at scripts/agent/services/models.py:138 with the docstring sentence at :133-134; construction at scripts/agent/services/session_restore.py:249 (fetched at :250); snapshot field `correlation_id` at scripts/agent/services/session_transition.py:63 and its `_capture()` assignment at :75; the agent_14 rows sit at :215/:246 (shifted from the plan's :214/:245 by predecessor index regeneration); the REQ-006 export-collision citations were corrected (cli_view.py has no write_file - the seam is scripts/agent/services/io_ports.py:18 and scripts/agent/commands/output_port.py:99/:229); 31/19/84 = 134 collected re-measured.

## Design decisions

- One prose list item removed; no field tables added (Issue Documentation Impact: "Do not add field tables").

## Alternatives considered

- Add a field table to the section (rejected - pinned out by the Issue).

## Implementation

### Target file
`docs/23_agent/agent_04_01_state-and-persistence-state-model.md`

### Procedure

1. In the docs commit (Plan phase 3): edit only the :44 sentence; run `uv run python tools/check_docs_quality.py` with the sibling docs row.

### Method

- One prose list item deleted.

### Details

- The sentence's remaining clauses stay verbatim; the `agent_04_01:44` pin in the target row is the exact edit location.

## Compatibility considerations

- Doc-only; other sections and predecessor sentences byte-identical.

## Security considerations

- Documentation only.

## Rollback considerations

- The docs commit reverts alone (Release unit 2).

## Validation plan

- `agent_04_01:44` lists five items with no "correlation id" (AC-4).
- `check_docs_quality.py` green (AC-4).

## Completion criteria

- The state-model doc describes the snapshot as exactly the fields rollback restores (REQ-004; AC-4).

## Out of Scope

- the generated index row (sibling procedure 07) and the source deletions (sibling procedures 01-03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Drop "correlation id," from the :44 prose list | Pending | — | — | REQ-004; commit 2; Plan step 3 |
| 2 | Run the docs gates with the sibling docs row | Pending | — | — | AC-4 |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/done/20261214-111832_sessrev008_drop-unread-dto-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-193953_sessrev008_drop-unread-dto-fields.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-075313
- **Related target files**: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
