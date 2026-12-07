## Goal
Make one pure module the single derivation point for a `shell_run` decision, so preview and applied execution read the same record instead of deriving values in five places (REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: preview parity

New module inside the shell package that returns a frozen plan record or a typed denial with a registry code. It reads no configuration, creates no process, calls no `setrlimit`, appends no audit event, and acquires no dedup row (REQ-001, REQ-005). The decision lives here rather than in `scripts/mcp_servers/shell/shell_server.py`, which is coverage-omitted in `pyproject.toml`, so the module is measured (AC-11).

## Assumptions
- The policy is injected as an argument: `ShellPolicy` (`scripts/shared/protocols/shell.py:30-60`) is the accepted set this Plan consumes and does not re-decide (plan Assumptions, frozen shellmcp001 Plan).
- The base environment is injected as an argument, as `build_command_env()` already is (`scripts/mcp_servers/shell/shell_service_static_helpers.py:266-282`), so the parity tests compare two consumers without configuration IO (plan Test seams).
- Execution identity is passed in, not looked up here: the uid/gid resolution happens at service init (`scripts/mcp_servers/shell/shell_service.py:289-313`) to keep the pwd lookup out of the child, so the plan builder takes the resolved identity as an argument and performs no `pwd` call.
- Effective-limit computation and the environment key-name view come from plan row 2: `compute_effective_limits` (new) and `command_env_key_names` (new).
- The denial code is read from the registry the frozen shellmcp002 Plan defines (`plans/done/20261207-072139_shellmcp002_shell-typed-outcome-contract.md` rows 2, 3); this row adds no code, so a new name would require that Plan's registry update (plan Assumptions).
- Import direction: the new module imports `scripts/mcp_servers/shell/shell_models.py`, `scripts/shared/protocols/shell.py`, and `scripts/mcp_servers/shell/shell_service_static_helpers.py`, and is imported by `scripts/mcp_servers/shell/shell_service.py`. It imports no `agent` module, so `uv run lint-imports` stays at 10 kept contracts (plan Assumptions, Design).
- The plan record carries names, numbers, and identifiers only, so the masked, truncated approval prompt (`_DRY_RUN_TEXT_LIMIT = 300`, `scripts/agent/tool_approval.py:102`) can show every field; raising that limit is out of scope and recorded as UNK-02.

## Design decisions
- One call computes every derived value in the REQ-003 order — normalization, argument contract, executable resolution, CWD validation, environment key policy, limit clamping, sandbox backend, identity — so the same call serves both paths and no stage re-derives anything (REQ-002, REQ-003).
- The builder returns a denial record rather than raising: the service decides what to report per path (plan Design, responsibility split), and the existing exception handlers in `scripts/mcp_servers/shell/shell_server.py:130-143` stay the applied-path reporters.
- The plan record is a frozen dataclass with one field per derived value and is internal to the shell package; nothing outside it reads it, so the only external observable changes are the preview payload and the published schema (plan Design, Public contract).
- `Effective limits` are the clamped values, not the request values: the clamp rule (`scripts/mcp_servers/shell/shell_service.py:504-505`) moves here, which is the move that reduces `_validate_arg_shape` at complexity D (22) rather than splitting the decision into two paths (plan Risk).

## Alternatives considered
- Keep the derivations in `ShellService` and let preview read them: rejected, because the five derivation sites are the defect this Plan removes (REQ-002), and preview would need a second validation path.
- Raise a domain exception from the builder for a denial: rejected, because the preview branch reports through the text payload plus the existing `dry_run` flag (`scripts/mcp_servers/dispatch.py:511-529`), so an exception would make preview and apply report differently, which is what AC-2 forbids.
- Put the builder in `shell_service.py`: rejected, because that file is the reporter and the measured module must stay free of process creation.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_execution_plan.py` (new)
### Procedure
1. Declare `ExecutionPlan` (new): one field per derived value — normalized vector, resolved executable, effective CWD, environment key names, effective timeout and output limits, sandbox backend, execution identity (REQ-001, AC-1).
2. Declare `PlanDenial` (new): the outcome and the registry code, with no plan fields, so a denied request produces no plan (REQ-004, AC-2).
3. Define `build_execution_plan` (new) taking the request, the injected `ShellPolicy`, the injected base environment, and the resolved identity, and running the stages in the REQ-003 order.
4. Move the argument-shape decision out of `ShellService._validate_arg_shape` (`scripts/mcp_servers/shell/shell_service.py:198`, `_validate_arg_shape` at `scripts/mcp_servers/shell/shell_service.py:322-345` path through the contract) into this function, so the contract check and the allowlist check have exactly one implementation (plan Risk mitigation).
5. Read the effective limits through `compute_effective_limits` (new) from plan row 2, and the environment key names through `command_env_key_names` (new), so this module does not reimplement either rule.
6. Return `PlanDenial` (new) for a refused stage using the code the shell mapping already produces; return `ExecutionPlan` when every stage passes.

### Method
One new module: two frozen records and one function. No process creation, no `setrlimit`, no audit append, no dedup acquisition, no configuration read.

### Details
- The CWD field is the resolved effective value, produced by the same rule as `ShellService._resolve_cwd` (`scripts/mcp_servers/shell/shell_service.py:365`), so the placeholder string the preview prints today (`scripts/mcp_servers/shell/shell_service.py:554`) has no source left (AC-8).
- The environment field holds key names only, never values, so the plan record cannot carry a credential (REQ-009, AC-6). Key names are treated as not secrets per UNK-03; the masker continues to protect values.
- The limits field records effective values only. This row must not state that a limit is enforceable: the parent observes only the exit result (UNK-01), so enforceability is asserted by no test here.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: plan row 6 creates `tests/mcp_servers/shell/test_shell_preview_plan_parity.py` and carries its own document, so this row has no companion.

## Compatibility considerations
- Consumer scan (plan Design, `tools/scan_change_consumers.py`): `scripts/agent/tool_arg_validator.py` and `scripts/agent/tool_approval.py` read the schema and the preview text and are not modified; `scripts/mcp_servers/dispatch.py`, `scripts/shared/resource_scope.py`, and `scripts/mcp_servers/shell/subprocess_runner.py` read the plan or the entry unchanged.
- `tests/mcp_servers/shell/test_shell_command_arg_contract.py`, `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`, and `tests/shared/protocols/test_shell_policy.py` read live definitions and must keep passing unchanged (AC-10).
- `scripts/mcp_servers/shell/shell_models.py` must not be imported by an Agent module (kept contract `agent-mcp-config-models` in `.importlinter`); this row adds no Agent import.
- Module size: the new file is under the `rules/tool-gates.md` `check_module_size.py` bound of 32768 B (plan Historical analysis).

## Security considerations
- The ADMIN tier is what makes a preview that approves a refused request a trust defect (plan Reason for Change); the tier is the declared `agent_safety_tier` of the `shell_run` entry (`scripts/mcp_servers/shell/shell_tools.py:59`), mapped to `RiskLevel.HIGH` by `_TIER_TO_RISK` (`scripts/agent/tool_policy.py:77-82`).
- The plan record is the smallest possible display surface: names, numbers, and identifiers, no environment values and no absolute path that was not supplied or resolved (REQ-009, AC-6).

## Rollback considerations
N/A: revert the commit; the module has no consumer outside the shell package.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_execution_plan.py`, `uv run mypy scripts/mcp_servers/shell/shell_execution_plan.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_preview_plan_parity.py tests/mcp_servers/shell/test_shell_preview_no_side_effect.py -q` (plan Validation plan).
- `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` (`rules/toolchain.md` section 7, AC-11).
- `uv run lint-imports`, `uv run python tools/check_module_size.py`, `uv run radon cc scripts/mcp_servers/shell -s -n C` (`rules/toolchain-extras.md`).
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Every derived value of an allowed request is computed once, in the REQ-003 order, and the record the preview reports is field-for-field the record applied execution uses (AC-1).
- A request applied execution would refuse yields `PlanDenial` (new) with the same outcome and code, and no plan record (AC-2).
- The new module reaches the 90% coverage threshold through the parity and no-side-effect tests, and `_validate_arg_shape` is no longer the highest-complexity decision in the shell scope.

## Out of Scope
- The policy rules themselves (allowlist, argument contract content, CWD, environment, identity decisions) owned by the frozen shellmcp001 Plan.
- The outcome and code vocabulary owned by the frozen shellmcp002 Plan.
- The audit event contract and the shell redaction module (frozen shellmcp003 Plan); preview emits no audit event, so no detail key is added.
- Reporting the plan per path (plan row 5) and the helper split this row consumes (plan row 2).
- `audit_log_path` deletion.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Consumes the two names plan row 2 creates. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Tests are plan rows 6 and 7; this row writes no test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | New module is measured; AC-11 threshold 90%. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is plan rows 13 and 14. |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-005
- **Source issue**: `issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-101849_shellmcp004_shell-preview-schema-parity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-183002
- **Related target files**: `scripts/mcp_servers/shell/shell_execution_plan.py`
