## Goal
Classify `shell_run` risk from the normalized vector instead of a raw command string (REQ-011).

## Scope
**Release unit**: normalized input form
One Agent-layer function, the risk classification path. Companions: the two Agent tool-policy tests.

## Assumptions
- The normalized vector is produced by `scripts/mcp_servers/shell/shell_models.py` (row 3); the Agent layer receives the request arguments, so this row reads the same `argv` the service consumes rather than re-deriving it.
- Risk tiers themselves are not changed by this Plan; only the input the classification reads changes (the risk-tier documentation is row 27's neighboring file, not modified here).
- The Plan-level gate recorded in the Notes cells.

## Design decisions
- Keep `_special_case_risk` returning HIGH when `argv` is missing or not a validated vector, so an unvalidated input cannot be classified as low risk (`scripts/agent/tool_policy.py:397-412`).
- Do not add a shell-specific parser in the Agent layer; the vector is already normalized by the model row.

## Alternatives considered
N/A: the Plan requires the Agent consumers to read the normalized vector; keeping `args.get("command")` would preserve the divergence AC-14 removes.

## Implementation
### Target file
`scripts/agent/tool_policy.py`
### Procedure
1. In `_special_case_risk` (`scripts/agent/tool_policy.py:397-412`) read `args.get("argv")` instead of `args.get("command")` for `shell_run`, and return HIGH when `argv` is absent or not a list.
2. Keep the safe-prefix behavior for a normalized vector that matches a known safe prefix, so the classification remains a prefix decision on tokens rather than on text.

### Method
Input-source change in one function; no new tier, no new prefix set.

### Details
- 178 `shell_run` occurrences in `tests/agent/test_tool_policy.py` construct `{"command": ...}`; those are the companion's scope, not this document's.
- The module is 22,947 B, below the 32,768 B gate.

### Companion test files
- `tests/agent/test_tool_policy.py`
  - Procedure: change `test_shell_run_no_command_defaults_to_high_risk` (`tests/agent/test_tool_policy.py:468`) and the safe-prefix cases to build `{"argv": [...]}` and assert the same risk outcomes for the normalized vector.
  - Validation: `uv run pytest tests/agent/test_tool_policy.py -q`.
The plan lists a second test row for this row, `tests/agent/test_tool_policy_comprehensive.py` (row 23), which carries its own design decisions, so it is covered by its own document rather than as a companion here.

## Compatibility considerations
- The Agent layer consumes the request arguments as a mapping, so a caller that still sends `command` is classified as unvalidated and returns HIGH, which is the fail-closed behavior, not a crash.
- Approval risk tiers and the approval gate behavior are unchanged, so `scripts/agent/tool_approval.py` is a verified consumer only.

## Security considerations
- Approval decided from text that is not the executed vector is the weakness this row closes: the operator approves the tokens that run (REQ-011, AC-14).
- Returning HIGH for an unvalidated vector keeps the highest tier as the default, consistent with the Plan's fail-closed posture.

## Rollback considerations
N/A: revert the commit; the row must land with the model and formatter rows of the same release unit.

## Validation plan
- `uv run ruff check scripts/agent/tool_policy.py`, `uv run mypy scripts/agent/tool_policy.py`.
- `uv run pytest tests/agent/test_tool_policy.py tests/agent/test_tool_policy_comprehensive.py -q`.
- `uv run python tools/check_mock_patch_targets.py` for the companion test changes, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `shell_run` risk is decided from the normalized vector, and no path reads a raw command string (REQ-011, AC-14).
- A request with no `argv` still classifies as HIGH.

## Out of Scope
- The approval preview text (row 10).
- Risk-tier definitions and the risk-tier documentation (row 27).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. |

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
- **Requirement ID**: REQ-011 (Agent-side consumers read the normalized vector)
- **Source issue**: `issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151910
- **Related target files**: `scripts/agent/tool_policy.py`, `tests/agent/test_tool_policy.py`
