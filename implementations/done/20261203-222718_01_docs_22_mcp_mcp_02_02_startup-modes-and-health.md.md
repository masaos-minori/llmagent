## Goal

Add the startup-only snapshot limitation statement to the `security` block section of the startup/health document (REQ-003, startup-only nature of the posture).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The `security` block section (lines 108-126) already carries the posture facts; only the boundary sentence is missing.

## Design decisions

- State only the boundary fact; handling rules remain owned by this document's existing section and ADR-004 — no restatement.

## Alternatives considered

- N/A: single-sentence docs addition.

## Implementation
### Target file
`docs/22_mcp/mcp_02_02_startup-modes-and-health.md`

### Procedure
- Insert one limitation sentence in the `security` block section after the existing posture facts.

### Method
- Sentence wording follows the code's own term: the posture is a snapshot taken at startup (`scripts/mcp_servers/file/common.py` calls it the "startup-time view"); later permission or directory changes do not change a published posture.

### Details
- Do not add new handling rules or duplicate the 503 semantics already present at line 126.

## Compatibility considerations

- N/A: docs-only change.

## Security considerations

- N/A: descriptive text only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- Fact check against `tests/shared/test_security_posture_contract.py` (must pass unchanged).
- `uv run python tools/check_docs_consistency.py --domain mcp` and `uv run python tools/run_validation_gates.py`; no findings.

## Completion criteria

- The section states the posture is a startup snapshot and later changes do not affect a published posture; checkers report no findings.

## Out of Scope

- Any change to the existing `security` block description or 503 wording.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-231017 | 20261203-231127 | Files: docs/22_mcp/mcp_02_02_startup-modes-and-health.md Startup-snapshot limitation sentence inserted after the posture facts paragraph |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261203-231127 | 20261203-231127 | run_validation_gates fast Pass; check_docs_consistency --domain mcp Pass; fact-check test 60 passed |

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
- **Requirement ID**: `REQ-003` (startup-only snapshot limitation)
- **Source issue**: `issues/20261130-093456_filemcp004_file-posture-config-docs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-161710_filemcp004_file-posture-config-docs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-222718
- **Related target files**: `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`
