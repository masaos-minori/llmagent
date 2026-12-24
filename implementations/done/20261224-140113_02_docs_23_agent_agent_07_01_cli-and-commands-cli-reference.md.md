## Goal
Correct the descriptions of `agent_07_08` and `agent_07_09` (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- Two table rows (lines 38 and 39).

## Assumptions
- Read the target passage and its owner document before editing.

- The Plan was frozen and its evidence re-verified at HEAD b85a53c50.

## Design decisions
- Minimal edit confined to the passages named in Procedure.

## Alternatives considered
- Deleting the `agent_07_01` index: rejected in the Plan Design (a test reads it and eleven documents cite it).

## Implementation
### Target file
`docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md`

### Procedure
- Replace the description `Slash commands: Context, Plan` by `Slash commands: Context, Compact, Plan`.
- Replace the description `Slash commands: Debug, Compact` by `Slash commands: Debug`.

### Method
- Read the two chapters' headings first to confirm `/compact` is in `agent_07_08` and `/debug` in `agent_07_09`; use Edit on each row.

### Details
- Keep the table and the file names unchanged.

## Compatibility considerations
- Documentation only; no identifier, anchor, or numbered heading changes.

## Security considerations
N/A: documentation only; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py "docs/23_agent/*.md"`
- `uv run python tools/check_docs_consistency.py --domain agent`
- `uv run pytest tests/docs/test_command_docs_sync.py -q`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The two descriptions match the chapters; the table still exists.

## Out of Scope
- The other rows.

- Any file not named as a target of the Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | done |
| 2 | Run the validation checks named in the Validation plan | Completed | — | — | done |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-132612_agentdoc001_agent-docs-three-corrections.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-134743_agentdoc001_agent-docs-three-corrections.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-140113
- **Related target files**: `docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md`

## Implementation result
No change made: the chapters were read before editing and both existing descriptions are accurate (`agent_07_09` has a `Compact Category` section; `agent_07_08` lists `/compact` in its Context table). The edit in Procedure was not applied.
