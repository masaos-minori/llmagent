## Goal
Make one pure module the single derivation point for a `shell_run` decision, so preview and applied execution read the same record instead of deriving values in five places (REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: preview parity

New module inside the shell package that returns a frozen plan record or a typed denial with a registry code. It reads no configuration, creates no process, calls no `setrlimit`, appends no audit event, and acquires no dedup row (REQ-001, REQ-005). The decision lives here rather than in `scripts/mcp_servers/shell/shell_server.py`, which is coverage-omitted in `pyproject.toml`, so the module is measured (AC-11).

## Assumptions
- The policy is injected as an argument: `ShellPolicy` (`scripts/shared/protocols/shell.py:23`, fields at `:37-51`) is the accepted set this Plan consumes and does not re-decide (plan Assumptions, frozen shellmcp001 Plan). Corrected citation, 2026-12-09.
- The base environment is injected as an argument, as `build_command_env()` already is (`scripts/mcp_servers/shell/shell_service_static_helpers.py:499-527`), so the parity tests compare two consumers without configuration IO (plan Test seams). Corrected citation, 2026-12-09.
- Execution identity is passed in, not looked up here: the uid/gid resolution happens at service init (`scripts/mcp_servers/shell/shell_service.py:294-306`) to keep the pwd lookup out of the child, so the plan builder takes the resolved identity as an argument and performs no `pwd` call. Corrected citation, 2026-12-09.
- Effective-limit computation and the environment key-name view come from plan row 2: `compute_effective_limits` (new) and `command_env_key_names` (new).
- The denial code is read from the registry the frozen shellmcp002 Plan defines (`plans/done/20261207-072139_shellmcp002_shell-typed-outcome-contract.md` rows 2, 3); this row adds no code, so a new name would require that Plan's registry update (plan Assumptions).
- Import direction: the new module imports `scripts/mcp_servers/shell/shell_models.py`, `scripts/shared/protocols/shell.py`, and `scripts/mcp_servers/shell/shell_service_static_helpers.py`, and is imported by `scripts/mcp_servers/shell/shell_service.py`. It imports no `agent` module, so `uv run lint-imports` stays at 10 kept contracts (plan Assumptions, Design).
- The plan record carries names, numbers, and identifiers only, so the masked, truncated approval prompt (`_DRY_RUN_TEXT_LIMIT = 300`, `scripts/agent/tool_approval.py:102`) can show every field; raising that limit is out of scope and recorded as UNK-02.
- **Step 3a correction (2026-12-09)**: the plan record is not a new symbol. `NormalizedExecutionPlan` already exists (`scripts/mcp_servers/shell/shell_models.py:336-351`) and `ShellService._build_execution_plan()` (`scripts/mcp_servers/shell/shell_service.py:332-358`) already is the single derivation point for the vector, the executable, the CWD, the environment, and the identity. Per the owner decision of 2026-12-09 this row extends that record with the three fields it does not carry today (environment key names, effective limits, sandbox backend), so the new symbols this row writes are `build_execution_plan` (new) and `PlanDenial` (new) only. The fields are declared by plan row 3's row, because `shell_service_static_helpers.py` imports `shell_models.py` (`:39`) and cannot be imported back.
- **Step 3a correction (2026-12-09)**: the dry-run branch already builds the plan before rendering the text (`scripts/mcp_servers/shell/shell_service.py:540-548`), so the Plan's claim that the text is built from request fields before any policy check is stale. What this row still owns is the single implementation of the stages, the display fields, and the denial record.
- Corrected citations: `ShellPolicy` is at `scripts/shared/protocols/shell.py:23`; `build_command_env()` at `scripts/mcp_servers/shell/shell_service_static_helpers.py:499-527`; identity resolution at service init at `scripts/mcp_servers/shell/shell_service.py:297-308`; `_validate_arg_shape` at `scripts/mcp_servers/shell/shell_service.py:191-271` and called through `_check_command` at `:315-330`; `_resolve_cwd` at `:376-428`; the clamp block at `:503-504`.
- Post-implementation positions (2026-12-09): the citations above describe the state before this row ran, so `tools/run_procedure_cycle_checks.py` reports them as drift. After the move, the argument decision is `check_argument_shape` at `scripts/mcp_servers/shell/shell_execution_plan.py:90` with the delegating entry point `_validate_arg_shape()` at `:182`, the CWD rule is `resolve_plan_cwd()` at `:202`, the clamp rule is the `limit_clamping` stage at `:318-325`, `ShellService._check_command()` is the thin wrapper at `scripts/mcp_servers/shell/shell_service.py:97`, the contract block is at `scripts/mcp_servers/shell/shell_models.py:325-443`, and `NormalizedExecutionPlan` is at `:484` with `EffectiveLimits` at `:484`'s preceding block (`EffectiveLimits` at `shell_models.py:484`, `NormalizedExecutionPlan` after it).

## Design decisions
- One call computes every derived value in the REQ-003 order — normalization, argument contract, executable resolution, CWD validation, environment key policy, limit clamping, sandbox backend, identity — so the same call serves both paths and no stage re-derives anything (REQ-002, REQ-003).
- The builder returns a denial record rather than raising: the service decides what to report per path (plan Design, responsibility split), and the existing exception handlers in `scripts/mcp_servers/shell/shell_server.py:130-143` stay the applied-path reporters. The service converts the returned record into `ShellAuthorizationError` carrying the reason code and raises it, which is what makes the approval gate block (row 5 Design decisions, user decision 2026-12-09); the builder itself does not raise.
- The plan record is a frozen dataclass with one field per derived value and is internal to the shell package; nothing outside it reads it, so the only external observable changes are the preview payload and the published schema (plan Design, Public contract). The record itself is not created here: it is extended in `shell_models.py` by plan row 3, so this row's new symbols are `build_execution_plan` (new) and `PlanDenial` (new) only.
- `Effective limits` are the clamped values, not the request values: the clamp rule (`scripts/mcp_servers/shell/shell_service.py:504-505`) moves here, which is the move that reduces `_validate_arg_shape` at complexity D (22) rather than splitting the decision into two paths (plan Risk).

## Alternatives considered
- Keep the derivations in `ShellService` and let preview read them: rejected, because the five derivation sites are the defect this Plan removes (REQ-002), and preview would need a second validation path.
- Raise a domain exception from the builder for a denial: rejected, because the preview branch reports through the text payload plus the existing `dry_run` flag (`scripts/mcp_servers/dispatch.py:511-529`), so an exception would make preview and apply report differently, which is what AC-2 forbids.
- Put the builder in `shell_service.py`: rejected, because that file is the reporter and the measured module must stay free of process creation.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_execution_plan.py` (new at plan time; created 2026-12-09 by this procedure, so its citations are checkable)
### Procedure
1. Extend `NormalizedExecutionPlan` (`scripts/mcp_servers/shell/shell_models.py:336-351`, declared by plan row 3 under the 2026-12-09 amendment) with the three fields it does not carry today — environment key names, effective timeout and output limits, sandbox backend — rather than declaring a new record. The four fields it already carries (normalized vector, resolved executable, effective CWD, execution identity) are unchanged (REQ-001, AC-1).
2. Declare `PlanDenial` (new): the outcome and the registry code, with no plan fields, so a denied request produces no plan (REQ-004, AC-2).
3. Define `build_execution_plan` (new) taking the request, the injected `ShellPolicy`, the injected base environment, and the resolved identity, and running the stages in the REQ-003 order.
4. Move the argument-shape decision out of `ShellService._validate_arg_shape` (`scripts/mcp_servers/shell/shell_service.py:191-271`, reached through `_check_command` at `:315-330`) into this function, so the contract check and the allowlist check have exactly one implementation (plan Risk mitigation). Corrected citation, 2026-12-09.
5. Read the effective limits through `compute_effective_limits` (new) from plan row 2, and the environment key names through `command_env_key_names` (new), so this module does not reimplement either rule.
6. Return `PlanDenial` (new) for a refused stage using the code the shell mapping already produces; return `ExecutionPlan` when every stage passes.

### Method
One new module: two frozen records and one function. No process creation, no `setrlimit`, no audit append, no dedup acquisition, no configuration read.

### Details
- The CWD field is the resolved effective value, produced by the same rule as `ShellService._resolve_cwd` (`scripts/mcp_servers/shell/shell_service.py:376-428`), so the placeholder string AC-8 names has no source left; the placeholder is already absent from current source (re-verified 2026-12-09), so this row keeps AC-8 satisfied rather than newly satisfying it.
- The environment field holds key names only, never values, so the plan record cannot carry a credential (REQ-009, AC-6). Key names are treated as not secrets per UNK-03; the masker continues to protect values.
- `_validate_arg_shape()` is this module's entry point for the argument decision and delegates to `check_argument_shape()`, the one implementation, so `ShellService._check_command()` holds no argument rule of its own and the service's cached allowlist set is no longer read (REQ-003). The missing-entry denial keeps its reason-code path: an allowlisted basename with no contract entry raises with the `code` field set to `REASON_CONTRACT_ENTRY_MISSING`, the rule `tests/mcp_servers/shell/test_shell_command_arg_contract.py:175-180` asserts. The delegating wrapper decides nothing, so the code that test reads is the implementation's, not a copy.
- The limits field records effective values only. This row must not state that a limit is enforceable: the parent observes only the exit result (UNK-01), so enforceability is asserted by no test here.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- **Complexity finding (2026-12-09, measured after the move)**: `uv run radon cc scripts/mcp_servers/shell -s -n C` reports `check_argument_shape` at D (24), up from the D (22) baseline of `_validate_arg_shape` before the move, because the allowlist membership test and the contract lookup now sit in the same function. The plan Risk claim that moving the clamp rule lowers the highest-complexity decision is not achieved: the clamp rule was never part of the argument decision, so this row moves the decision without reducing its complexity. The claim in Completion criteria that the decision "is no longer the highest-complexity decision" is satisfied only in the sense that the decision has one site; the complexity itself did not fall. The gate itself passes as a report (`-n C` lists C or worse), and the highest-complexity entry is the same decision, not a new one.

### Companion test files
N/A: plan row 6 creates `tests/mcp_servers/shell/test_shell_preview_plan_parity.py` and carries its own document, so this row has no companion.

## Compatibility considerations
- Consumer scan (plan Design, `tools/scan_change_consumers.py`): `scripts/agent/tool_arg_validator.py` and `scripts/agent/tool_approval.py` read the schema and the preview text and are not modified; `scripts/mcp_servers/dispatch.py`, `scripts/shared/resource_scope.py`, and `scripts/mcp_servers/shell/subprocess_runner.py` read the plan or the entry unchanged.
- `tests/mcp_servers/shell/test_shell_command_arg_contract.py`, `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`, and `tests/shared/protocols/test_shell_policy.py` read live definitions and must keep passing unchanged (AC-10).
- `scripts/mcp_servers/shell/shell_models.py` must not be imported by an Agent module (kept contract `agent-mcp-config-models` in `.importlinter`); this row adds no Agent import.
- Module size: the new file is under the `rules/tool-gates.md` `check_module_size.py` bound of 32768 B (plan Historical analysis).

## Security considerations
- The ADMIN tier is what makes a preview that approves a refused request a trust defect (plan Reason for Change); the tier is the declared `agent_safety_tier` of the `shell_run` entry (`scripts/mcp_servers/shell/shell_tools.py:59`), mapped to `RiskLevel.HIGH` by `_TIER_TO_RISK` (`scripts/agent/tool_policy.py:78`). Corrected citation, 2026-12-09.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-181339 | 20261209-181339 | Consumes the two names plan row 2 creates. Applied 2026-12-09. Files: scripts/mcp_servers/shell/shell_execution_plan.py (new), scripts/mcp_servers/shell/shell_service.py (duplicate decision body and the four decision-state attributes removed). Post-implementation citations recorded in Details. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Tests are plan rows 6 and 7; this row writes no test. No test change by this row; tests are plan rows 6 and 7. test_shell_command_arg_contract.py passes unchanged (18 passed): AC-10. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-181339 | 20261209-195000 | New module is measured; AC-11 threshold 90%. ruff check/format, mypy, lint-imports (10 contracts), check_mock_patch_targets, check_docstrings, check_module_size, run_validation_gates pass. Full-suite run pending at end of batch. radon: check_argument_shape D 24 vs 22 baseline, plan Risk claim not achieved. Full-suite run at end of batch (2026-12-09): 18663 passed, 4 skipped, 0 failed with the plan marker filter; diff-cover 95 percent against the 90 threshold. The first run reported one failure in tests, and no target file of this batch is affected: the failing case tests/agent/test_agent_session.py TestSessionIdConcurrency test_concurrent_starts_all_persisted passes in isolation and on rerun, so it is a flaky parallel-execution failure unrelated to this batch. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is plan rows 13 and 14. |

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
