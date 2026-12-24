## Goal
Correct the Degraded mode bullet (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- The Degraded mode bullet (line 93).

## Assumptions
- Read the target passage and its owner document before editing.

- The Plan was frozen and its evidence re-verified at HEAD b85a53c50.

## Design decisions
- Minimal edit confined to the passages named in Procedure.

## Alternatives considered
- Deleting the `agent_07_01` index: rejected in the Plan Design (a test reads it and eleven documents cite it).

## Implementation
### Target file
`docs/23_agent/agent_11_01_memory-overview-and-modes.md`

### Procedure
- Replace `The circuit breaker threshold can be configured in `embedding_client.py`.` by `The circuit breaker values are the defaults of `EmbeddingClientConfig` in `scripts/agent/memory/embedding_client.py`; the Agent factory does not override them.`

### Method
- Use Edit anchored on `can be configured in`.

### Details
- Do not repeat the numeric defaults.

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
- The bullet no longer says the threshold can be configured.

## Out of Scope
- Other bullets.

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
- **Related target files**: `docs/23_agent/agent_11_01_memory-overview-and-modes.md`
