## Goal
Modify the shell_run path checks to use the request cwd and resolved paths.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/agent/tool_policy.py`.

## Assumptions
- None beyond the Plan.

## Design decisions
- `_effective_cwd`, `_resolve_confined` and `_is_protected` in tool_policy.py; only tightens.

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`scripts/agent/tool_policy.py`
### Procedure
Replace `_check_positional_args` with `_check_paths`; add the three helpers; use `_is_protected` in `_escalate_for_path`.
### Method
Direct edit.
### Details
REQ-001: shell_run is auto-approved only with an absolute, existing cwd inside allowed_root and unprotected, and with every path candidate resolved against it meeting the same checks.
REQ-002: Protected paths also match the resolved form of declared path arguments of other tools.

### Companion test files
- `tests/agent/test_tool_policy.py`
  - Procedure: Pass a cwd to shell_run calls and add the reproduced cases.
  - Validation: `uv run pytest tests/agent/test_tool_policy.py -q`
- `tests/agent/test_tool_approval_risk.py`
  - Procedure: Pass a cwd to shell_run calls.
  - Validation: `uv run pytest tests/agent/test_tool_approval_risk.py -q`
- `tests/agent/test_tool_policy_comprehensive.py`
  - Procedure: Pass a cwd to shell_run calls.
  - Validation: `uv run pytest tests/agent/test_tool_policy_comprehensive.py -q`

## Compatibility considerations
N/A: no signature, schema or setting changes.

## Security considerations
Only tightens a control; no new input or trust boundary.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent -q -n logical`

## Completion criteria
- The requirements hold and the validation passes.

## Out of Scope
- Widening any command or prefix; shell server policy; check_allowed_root.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261226-001137 | 20261226-001137 | Implemented and validated |
| 2 | Run the validation | Completed | 20261226-001137 | 20261226-001137 | Implemented and validated |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-235850_shellcwd001_check-shell-run-auto.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-001111_shellcwd001_check-shell-run-auto.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-001117
- **Related target files**: `scripts/agent/tool_policy.py`, `tests/agent/test_tool_policy.py`, `tests/agent/test_tool_approval_risk.py`, `tests/agent/test_tool_policy_comprehensive.py`
