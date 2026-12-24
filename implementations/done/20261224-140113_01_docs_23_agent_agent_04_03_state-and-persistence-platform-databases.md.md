## Goal
Correct the platform database definition (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- The sentence at line 38 that defines `platform database`.

## Assumptions
- Read the target passage and its owner document before editing.

- The Plan was frozen and its evidence re-verified at HEAD b85a53c50.

## Design decisions
- Minimal edit confined to the passages named in Procedure.

## Alternatives considered
- Deleting the `agent_07_01` index: rejected in the Plan Design (a test reads it and eleven documents cite it).

## Implementation
### Target file
`docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`

### Procedure
- Replace `names the four databases that have path keys in the DB-layer configuration, as defined by [db_08](...)` by `names the four databases that [db_08](../41_db/db_08_active_databases.md) defines: `rag.sqlite`, `session.sqlite`, and `workflow.sqlite`, which have path keys in the DB-layer configuration, and `eventbus.sqlite`, whose path is `db_path` in `config/eventbus.toml``; keep the rest of the sentence unchanged.

### Method
- Use Edit anchored on `have path keys in the DB-layer configuration`.

### Details
- Keep the db_08 link target unchanged.

## Compatibility considerations
- Documentation only; no identifier, anchor, or numbered heading changes.

## Security considerations
N/A: documentation only; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py "docs/23_agent/*.md"`
- `uv run python tools/check_docs_consistency.py --domain agent`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The sentence no longer says all four have DB-layer path keys.

## Out of Scope
- Other paragraphs.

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
- **Related target files**: `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`
