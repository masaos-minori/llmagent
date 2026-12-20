## Goal
- Replace the three cross-module private-name contracts on the agent startup path with public symbols in the owning modules, and update every consumer of those symbols so no module reads a private name owned by another module.

## Priority
Low

## Scope
- **In-Scope**:
  - Rename `_mask_secrets` to `mask_secrets` in `scripts/agent/secrets_masker.py` (definition, internal uses, module docstring) and update all consumers found in Step 3.
  - Rename `_generate_session_title` to `generate_session_title` in `scripts/agent/commands/cmd_session.py` (method, module docstring line) and update all consumers found in Step 3.
  - No compat alias is introduced; the rename is the contract change.
- **Out-of-Scope**:
  - Other private-name uses elsewhere in the codebase that are not consumers of these two symbols.
  - `services/routing_drift.py` behavior.
  - Refactoring module internals; rename-expose only (issue AI Implementation Instruction). The delegation wrapper `_mask_secrets` in `scripts/agent/shared/retry_helper.py` keeps its own name and only changes the symbol it calls.
- **Dependencies**: N/A: none.

## Background
Three startup-path call sites reach across module boundaries through private names: `scripts/agent/startup_component_init.py` calls `self._cmds._generate_session_title` (the method defined in `scripts/agent/commands/cmd_session.py`), and `scripts/agent/startup_mcp_starter.py` and `scripts/agent/http_lifecycle_health_checker.py` import `_mask_secrets` from `scripts/agent/secrets_masker.py`. Consumer scan at Step 3 found that the private names have grown well beyond the three startup call sites: `_mask_secrets` has 10 further `scripts/` consumers (`scripts/agent/commands/cmd_mcp.py`, `scripts/agent/http_lifecycle_errors.py`, `scripts/agent/tool_approval.py`, `scripts/agent/tool_output.py`, `scripts/agent/tool_result_formatter.py`, `scripts/agent/turn_persistence.py`, `scripts/agent/wal_checkpoint_manager.py`, `scripts/agent/shared/retry_helper.py`, internal uses in `scripts/agent/secrets_masker.py`, and `tests/agent/test_secrets_masker.py`), and `_generate_session_title` has 11 call sites in `tests/agent/commands/test_agent_cmd_session.py` plus a docstring mention in `tests/agent/test_resource_shutdown_coordinator.py`. `tools/check_compat_shims.py` reports no registered shims, and its stated policy is that compat leftovers such as re-export stubs must not appear in active source; the repository currently has none.

## Problem
Private-name contracts are unenforced: renaming the owning symbol breaks every consumer at runtime rather than statically, and the compat-shim gate cannot see direct imports of private names. A partial fix that keeps a private core plus a public alias would itself be a compat leftover contrary to the gate's policy, and the issue's own grep check (no cross-module users of the private names) cannot pass while out-of-scope consumers still import the private name.

## Reason for Change
Low-cost consolidation of private-name contracts into public symbols before the next rename drifts; the consumer set is already larger than the issue's three call sites, so a full rename is now the only decision that satisfies the issue's acceptance criteria and the repository's no-shim policy.

## Implementation Intent
Rename the two symbols to public names in the owning modules, update every consumer (source and test) to the public names, keep masking and redaction behavior identical, and keep exception and control flow untouched.

## Requirements
- `REQ-001`: `scripts/agent/secrets_masker.py` defines the public `mask_secrets` and `scripts/agent/commands/cmd_session.py` defines the public `generate_session_title`; the private definitions do not remain, and no compat alias is introduced anywhere.
- `REQ-002`: Every consumer of the two symbols uses the public name; the grep check finds no cross-module user of the private names.
- `REQ-003`: Masking behavior and log-line redaction are unchanged; existing tests keep passing.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/secrets_masker.py` | Modify: rename the definition `_mask_secrets` to `mask_secrets` and update the module's internal uses | The symbol is private while every consumer reaches it across the module boundary | REQ-001; AC-1 | `scripts/agent/secrets_masker.py` defines `_mask_secrets` (line 50) and calls it in `detects_secrets` (line 60) and `redact_url` (line 74); the module docstring names no symbol, so no docstring change is required (rechecked at Step 2 revalidation) | `tests/agent/test_secrets_masker.py` (row 14) | Verified |
| `scripts/agent/commands/cmd_session.py` | Modify: rename the method `_generate_session_title` to `generate_session_title` and update the module docstring symbol list | The method is private while `scripts/agent/startup_component_init.py` calls it across the class boundary | REQ-001; AC-1 | `scripts/agent/commands/cmd_session.py` defines `async def _generate_session_title` and lists it in the module docstring symbol table (checked in Step 3) | `tests/agent/commands/test_agent_cmd_session.py` (row 15) | Verified |
| `scripts/agent/startup_component_init.py` | Modify: switch the `on_first_turn=self._cmds._generate_session_title` argument to the public method | Issue call site 1: cross-module private access on the startup path | REQ-002; AC-2 | `scripts/agent/startup_component_init.py` `on_first_turn=self._cmds._generate_session_title` in `_init_orchestrator` (checked in Step 3) | `tests/agent/test_resource_shutdown_coordinator.py` (row 16) | Verified |
| `scripts/agent/startup_mcp_starter.py` | Modify: switch the `from agent.secrets_masker import _mask_secrets` import and its use to `mask_secrets` | Issue call site 2: cross-module private import on the startup path | REQ-002; AC-2 | `scripts/agent/startup_mcp_starter.py` module-level import and use of `_mask_secrets` in the retry error path (checked in Step 3) | `tests/agent/test_startup_mcp_lifecycle.py` | Verified |
| `scripts/agent/http_lifecycle_health_checker.py` | Modify: switch the `from agent.secrets_masker import _mask_secrets, redact_url` import and its use to `mask_secrets` | Issue call site 3: cross-module private import on the startup path | REQ-002; AC-2 | `scripts/agent/http_lifecycle_health_checker.py` module-level import of `_mask_secrets` (line 39) and its use in the stderr masking line (line 176) | `tests/agent/test_http_lifecycle_health_check.py` (the test module that imports this module; the previously cited `tests/agent/test_http_lifecycle_health_checker.py` does not exist, corrected at Step 2 revalidation) | Verified |
| `scripts/agent/commands/cmd_mcp.py` | Modify: switch its `_mask_secrets` import and use to `mask_secrets` | Consumer of the renamed symbol; the rename breaks it unless updated | REQ-002; AC-2 | `scripts/agent/commands/cmd_mcp.py` module-level `from agent.secrets_masker import _mask_secrets, redact_path` (checked in Step 3, consumer scan) | existing tests that import the module | Verified |
| `scripts/agent/http_lifecycle_errors.py` | Modify: switch its `_mask_secrets` import and use to `mask_secrets` | Consumer of the renamed symbol; the rename breaks it unless updated | REQ-002; AC-2 | `scripts/agent/http_lifecycle_errors.py` module-level import of `_mask_secrets` and use in `masked = _mask_secrets(tail)` (checked in Step 3, consumer scan) | existing tests that import the module | Verified |
| `scripts/agent/tool_approval.py` | Modify: switch its `_mask_secrets` import and uses to `mask_secrets` | Consumer of the renamed symbol; the rename breaks it unless updated | REQ-002; AC-2 | `scripts/agent/tool_approval.py` module-level import of `_mask_secrets` and three uses (lines 157, 166, 171) in dry-run error and output text (rechecked at Step 2 revalidation) | existing tests that import the module | Verified |
| `scripts/agent/tool_output.py` | Modify: switch its `_mask_secrets` import and uses to `mask_secrets` | Consumer of the renamed symbol; the rename breaks it unless updated | REQ-002; AC-2 | `scripts/agent/tool_output.py` module-level import (line 13) and two uses (lines 49, 55), rechecked at Step 2 revalidation | existing tests that import the module | Verified |
| `scripts/agent/tool_result_formatter.py` | Modify: switch its `_mask_secrets` import and use to `mask_secrets` | Consumer of the renamed symbol; the rename breaks it unless updated | REQ-002; AC-2 | `scripts/agent/tool_result_formatter.py` module-level import and use in `return _mask_secrets(value)` (line 61) | existing tests that import the module | Verified |
| `scripts/agent/turn_persistence.py` | Modify: switch its `_mask_secrets` import and use to `mask_secrets` | Consumer of the renamed symbol; the rename breaks it unless updated | REQ-002; AC-2 | `scripts/agent/turn_persistence.py` module-level import and use in the exception message f-string (checked in Step 3, consumer scan) | existing tests that import the module | Verified |
| `scripts/agent/wal_checkpoint_manager.py` | Modify: switch its `_mask_secrets` import and use to `mask_secrets` | Consumer of the renamed symbol; the rename breaks it unless updated | REQ-002; AC-2 | consumer scan candidate `scripts/agent/wal_checkpoint_manager.py` for `_mask_secrets` (checked in Step 3) | existing tests that import the module | Verified |
| `scripts/agent/shared/retry_helper.py` | Modify: switch the deferred import inside the `_mask_secrets` wrapper to `mask_secrets`; the wrapper keeps its own name | Consumer of the renamed symbol; the rename breaks it unless updated | REQ-002; AC-2 | `scripts/agent/shared/retry_helper.py` `_mask_secrets` wrapper does `from agent.secrets_masker import _mask_secrets as _ms` (checked in Step 3) | `tests/agent/test_retry_helper.py` | Verified |
| `tests/agent/test_secrets_masker.py` | Modify: switch its import, all uses, and its docstring mentions of `_mask_secrets` to `mask_secrets` | Test consumer of the renamed symbol; the rename breaks it unless updated; its docstrings also name the private symbol, so AC-2's grep check cannot pass without them | REQ-002, REQ-003; AC-2, AC-3 | `tests/agent/test_secrets_masker.py` imports `_mask_secrets` (line 13), uses it at 33 call sites, and names it in the module and class docstrings (lines 1, 20); 36 occurrences measured at Step 2 revalidation | itself | Verified |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify: switch the 11 `cmd._generate_session_title(...)` call sites to `cmd.generate_session_title(...)` | Test consumer of the renamed method; the rename breaks it unless updated | REQ-002, REQ-003; AC-2, AC-3 | `tests/agent/commands/test_agent_cmd_session.py` calls `cmd._generate_session_title` at 11 locations (lines 573, 593, 612, 627, 645, 664, 695, 728, 748, 770, 836), remeasured at Step 2 revalidation | itself | Verified |
| `tests/agent/test_resource_shutdown_coordinator.py` | Modify: update the docstring mention of `_generate_session_title` | The docstring names the private method as the stand-in; it would contradict the renamed method after AC-2's grep check | REQ-002; AC-2 | `tests/agent/test_resource_shutdown_coordinator.py` docstring "A stand-in for ``_generate_session_title``" (checked in Step 3, consumer scan) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `.importlinter` | Confirms no contract is affected: every consumer stays inside the `agent` package, so no cross-layer edge is added or moved | REQ-002 |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | The consumer scan grouped its retry-policy citation under `_mask_secrets`; read to confirm the cited text names no symbol, so the ADR is not affected | REQ-001 |
| `tools/check_compat_shims.py` | The no-shim policy the decision rests on: the gate's stated purpose is that compat leftovers such as re-export stubs must not appear in active source | REQ-001 decision |

## Acceptance Criteria
- AC-1 (REQ-001): Both owning modules define the public symbols; no private definition of these two symbols remains anywhere, and no compat alias exists.
- AC-2 (REQ-002): The grep check finds no cross-module user of `_mask_secrets` or `_generate_session_title`; the three startup call sites use the public names.
- AC-3 (REQ-003): `tests/agent/test_secrets_masker.py`, `tests/agent/commands/test_agent_cmd_session.py`, and the consumer modules' existing tests pass with no behavior change.

## Tests
- No new tests (issue Testing Expectations). The AC-2 grep check is documented as manual verification: `rg -n "_mask_secrets|_generate_session_title" scripts/ tests/` must find no cross-module user after the change.
- REQ-003: targeted existing tests must keep passing: `uv run pytest tests/agent/test_secrets_masker.py tests/agent/commands/test_agent_cmd_session.py tests/agent/test_resource_shutdown_coordinator.py tests/agent/test_retry_helper.py tests/agent/test_startup_mcp_lifecycle.py`, then the fast test suite (`uv run pytest -m "not integration and not production_paths_allowed and not repo_scan"`).

## Documentation Impact
N/A: no `docs/` file names either symbol; the generated reference table row for `retry_helper.py` cites only the public function, and no guarded `AUTO-GENERATED` block lists these private symbols (checked in Step 3). The `cmd_session.py` module docstring symbol list is part of row 2.

## Assumptions
- Full rename is taken as the recommended option over the issue's narrow three-call-site reading: keeping private cores plus public aliases would be a compat leftover against the `tools/check_compat_shims.py` policy, and the issue's own grep check cannot pass with out-of-scope consumers still importing the private names. The issue's Out-of-Scope line is treated as a scope tension resolved by this decision, recorded as UNK-01.
- The issue's Unresolved Question (whether cross-module private-name access is an accepted pattern anywhere) is answered for these two symbols by the rename; other private names elsewhere are untouched and remain open for the owner.
- `tests/agent/test_secrets_masker.py` asserts masking behavior, not the symbol name, so renaming does not change its expectations; no test patches either symbol as a string target (checked in Step 3).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the repository intends cross-module private-name access as an accepted pattern elsewhere (the issue's Needs-confirmation question) | No convention statement in `rules/` or `skills/DESIGN.md` either way; `tools/check_compat_shims.py` only bans compat leftovers, not private imports | Owner decision; the Plan proceeds with the recommended full rename for these two symbols only | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/secrets_masker.py` | Modify | Low | 1 | 2 | not applicable (rsynced) |
| `scripts/agent/commands/cmd_session.py` | Modify | Medium: private contract with 11 test call sites; highest churn among targets | 12 | 4 | not applicable (rsynced) |
| `scripts/agent/startup_component_init.py` | Modify | Low | 3 | 2 | not applicable (rsynced) |
| `scripts/agent/startup_mcp_starter.py` | Modify | Low | 6 | 2 | not applicable (rsynced) |
| `scripts/agent/http_lifecycle_health_checker.py` | Modify | Low | 5 | 2 | not applicable (rsynced) |
| `scripts/agent/commands/cmd_mcp.py` | Modify | Low | 6 | 3 | not applicable (rsynced) |
| `scripts/agent/http_lifecycle_errors.py` | Modify | Low | 3 | 2 | not applicable (rsynced) |
| `scripts/agent/tool_approval.py` | Modify | Low | 5 | 4 | not applicable (rsynced) |
| `scripts/agent/tool_output.py` | Modify | Low | 2 | 3 | not applicable (rsynced) |
| `scripts/agent/tool_result_formatter.py` | Modify | Low | 3 | 4 | not applicable (rsynced) |
| `scripts/agent/turn_persistence.py` | Modify | Low | 1 | 2 | not applicable (rsynced) |
| `scripts/agent/wal_checkpoint_manager.py` | Modify | Low | 3 | 2 | not applicable (rsynced) |
| `scripts/agent/shared/retry_helper.py` | Modify | Low | 3 | 2 | not applicable (rsynced) |
| `tests/agent/test_secrets_masker.py` | Modify | Low | 2 | 2 | not applicable (`deploy.sh` syncs `scripts/` and `registry/`, not `tests/`) |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low | 13 | 2 | not applicable (`deploy.sh` syncs `scripts/` and `registry/`, not `tests/`) |
| `tests/agent/test_resource_shutdown_coordinator.py` | Modify | Low | 4 | 2 | not applicable (`deploy.sh` syncs `scripts/` and `registry/`, not `tests/`) |

## Design
- Decision (recommended, full rename): rename both symbols to public names and update all consumers; no compat alias. Rationale: `tools/check_compat_shims.py` states that compat leftovers such as re-export stubs must not appear in active source and the repository currently has zero registered shims; an alias option would create the repository's first such leftover and would make the issue's grep-based acceptance check impossible while out-of-scope consumers still import the private names.
- Consumer scan recorded (Step 3, `uv run python tools/scan_change_consumers.py --seed _mask_secrets` and `--seed _generate_session_title`): 11 `scripts/` files contain `_mask_secrets` (the definition module plus 10 consumers, remeasured at Step 2 revalidation) and 4 files contain `_generate_session_title`; every measured file is recorded as a target row; no `docs/` file contains either symbol, so the ADR citation candidate is `not affected: the cited text names no symbol`; the patch-or-import candidates in `tests/agent/commands/test_agent_cmd_session.py` are covered by row 15 (no `patch(...)` string targets either symbol, checked in Step 3).
- Architecture: all renames stay inside the `agent` package; `.importlinter` contracts are unaffected (10 contracts, all KEPT, run in Step 5). No shared constant, no schema, no public interface change beyond private-to-public.
- Predictable fallout check (Step 3/5): no target file is baselined by `tools/check_module_size_tools_baseline.txt`; the module-size gate runs as part of `uv run python tools/run_validation_gates.py`; no generated `AUTO-GENERATED` block lists these private symbols; no pinned count depends on them; `tools/check_mock_patch_targets.py` sees no new patch target.
- Cross-plan overlap judged: `scripts/agent/shared/retry_helper.py` is also targeted by the retry-observability Plan (startuprev004). Judged compatible: this Plan changes only the symbol the wrapper imports; that Plan changes the first-attempt except body and the second-failure masking construction. The wrapper's name and delegation remain. Implement in either order.
- Historical: churn and bus factor for every target row recorded in `Affected areas` from `git log` (30-day churn and distinct authors at HEAD `003da1d63`).

## Implementation steps
1. **Phase 1: Rename in the owning modules**
   - [ ] Rename `_mask_secrets` to `mask_secrets` in `scripts/agent/secrets_masker.py` (REQ-001; row 1), including its internal uses; the module docstring names no symbol, so it is not touched (rechecked at Step 2 revalidation).
   - [ ] Rename `_generate_session_title` to `generate_session_title` in `scripts/agent/commands/cmd_session.py` (REQ-001; row 2), including the module docstring symbol list.
2. **Phase 2: Update consumers**
   - [ ] Update the three startup-path call sites to the public names in `scripts/agent/startup_component_init.py`, `scripts/agent/startup_mcp_starter.py`, `scripts/agent/http_lifecycle_health_checker.py` (REQ-002; rows 3, 4, 5).
   - [ ] Update the remaining `scripts/` consumers to `mask_secrets` in `scripts/agent/commands/cmd_mcp.py`, `scripts/agent/http_lifecycle_errors.py`, `scripts/agent/tool_approval.py`, `scripts/agent/tool_output.py`, `scripts/agent/tool_result_formatter.py`, `scripts/agent/turn_persistence.py`, `scripts/agent/wal_checkpoint_manager.py`, and the `scripts/agent/shared/retry_helper.py` wrapper body (REQ-002; rows 6 through 13).
3. **Phase 3: Update test consumers**
   - [ ] Update `tests/agent/test_secrets_masker.py` (row 14), the 11 call sites in `tests/agent/commands/test_agent_cmd_session.py` (row 15), and the docstring mention in `tests/agent/test_resource_shutdown_coordinator.py` (row 16) to the public names (REQ-002, REQ-003).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the grep check of Tests (AC-2), the targeted tests, then `uv run python tools/run_validation_gates.py` including the compat-shims, mock-patch-targets, and module-size gates (REQ-002, REQ-003; all rows).
   - [ ] Hand off to `skills/deploy/SKILL.md` for the `scripts/` changes; prerequisite: the change is committed and pushed first, and deploying is the user's decision (approval gate). No `deploy.sh` line change is needed because `scripts/` is rsynced wholesale.

### Release units
**Unit**: rename-rollout | **Phases**: 1, 2, 3 | **Reason**: the definition rename breaks every consumer and test until Phases 2 and 3 land; the phases land together in one commit and cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Consumers of both symbols | Manual grep check (documented per the issue's Testing Expectations) | `rg -n "_mask_secrets\|_generate_session_title" scripts/ tests/` | No cross-module user of either private name remains; only the local wrapper name in `scripts/agent/shared/retry_helper.py` may match, which is that module's own private function, not a consumer of `agent.secrets_masker` |
| Affected modules | Unit (existing tests) | `uv run pytest tests/agent/test_secrets_masker.py tests/agent/commands/test_agent_cmd_session.py tests/agent/test_resource_shutdown_coordinator.py tests/agent/test_retry_helper.py tests/agent/test_startup_mcp_lifecycle.py` | Pass; no behavior change |
| Whole suite (no new tests) | Unit regression | `uv run pytest -m "not integration and not production_paths_allowed and not repo_scan"` | Pass |
| Import contracts | Architecture gate | `uv run lint-imports` | 10 contracts, all KEPT; no moved cross-layer edge |
| Compat-shim policy | Static gate | `uv run python tools/check_compat_shims.py` | Clean; no alias introduced by this Plan |
| Mock patch targets | Static gate | `uv run python tools/check_mock_patch_targets.py` | Clean; no patch string targets the renamed symbols |
| Changed lines coverage | Diff-scoped coverage | `rules/toolchain.md` section 7 sequence without `--fail-under` | Baseline recorded in Step 5: no measurable diff-coverage lines at HEAD `003da1d63` (nothing changed yet); the Plan must raise diff coverage to the section 7 threshold of 90 percent when the change lands; renamed import lines execute at module import under existing tests, and renamed call sites execute through existing test call sites |
| Module size | Static gate | `uv run python tools/run_validation_gates.py` | Pass; no target row is baselined (checked in Step 3) |

## Risks
- **Risk**: The consumer scan lists candidates only, so a dynamic reference (getattr, string import) could remain after the rename. → **Mitigation**: The Tests grep check is run against the whole tree after the change; no dynamic access to either symbol was found in Step 3.
- **Risk**: The full rename contradicts the issue's Out-of-Scope line for consumers outside the three call sites. → **Mitigation**: Recorded as UNK-01; the issue's own acceptance check cannot pass without updating consumers, and the no-shim policy forbids the alias alternative; the owner can revert to the narrow option only by accepting a compat alias, which the gate's purpose contradicts.
- **Risk**: `tests/agent/commands/test_agent_cmd_session.py` patches module-level symbols that could re-anchor to the renamed method. → **Mitigation**: Step 3 confirmed no `patch(...)` string references either symbol; the mock-patch-targets gate covers any added patch.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rename the two symbols in the owning modules (rows 1, 2) | Completed | — | 20261220-081225 |  |
| 2 | Update the startup-path call sites and remaining `scripts/` consumers (rows 3 through 13) | Completed | — | 20261220-081225 |  |
| 3 | Update the test consumers (rows 14, 15, 16) | Completed | — | 20261220-081225 |  |
| 4 | Run the grep check, tests, gates, and the deployment hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-233250_01_scripts_agent_secrets_masker.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261219-233250_02_scripts_agent_commands_cmd_session.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261219-233250_03_scripts_agent_startup_component_init.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261219-233250_04_scripts_agent_startup_mcp_starter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261219-233250_05_scripts_agent_http_lifecycle_health_checker.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261219-233250_06_scripts_agent_commands_cmd_mcp.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261219-233250_07_scripts_agent_http_lifecycle_errors.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261219-233250_08_scripts_agent_tool_approval.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261219-233250_09_scripts_agent_tool_output.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261219-233250_10_scripts_agent_tool_result_formatter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261219-233250_11_scripts_agent_turn_persistence.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261219-233250_12_scripts_agent_wal_checkpoint_manager.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261219-233250_13_scripts_agent_shared_retry_helper.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261219-233250_14_tests_agent_test_secrets_masker.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-233250_15_tests_agent_commands_test_agent_cmd_session.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-233250_16_tests_agent_test_resource_shutdown_coordinator.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261219-215115_startuprev003_startup-private-name-coupling.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-223925
- **Evidence revision**: 003da1d637776ccbb7073bfa348eb2aaa31662ab
- **Related target files**: `scripts/agent/secrets_masker.py`, `scripts/agent/commands/cmd_session.py`, `scripts/agent/startup_component_init.py`, `scripts/agent/startup_mcp_starter.py`, `scripts/agent/http_lifecycle_health_checker.py`, `scripts/agent/commands/cmd_mcp.py`, `scripts/agent/http_lifecycle_errors.py`, `scripts/agent/tool_approval.py`, `scripts/agent/tool_output.py`, `scripts/agent/tool_result_formatter.py`, `scripts/agent/turn_persistence.py`, `scripts/agent/wal_checkpoint_manager.py`, `scripts/agent/shared/retry_helper.py`, `tests/agent/test_secrets_masker.py`, `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/test_resource_shutdown_coordinator.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/secrets_masker.py` | 1 | AC-1 | `tests/agent/test_secrets_masker.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/commands/cmd_session.py` | 1 | AC-1 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/startup_component_init.py` | 2 | AC-2 | `tests/agent/test_resource_shutdown_coordinator.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/startup_mcp_starter.py` | 2 | AC-2 | `tests/agent/test_startup_mcp_lifecycle.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/http_lifecycle_health_checker.py` | 2 | AC-2 | `tests/agent/test_http_lifecycle_health_checker.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/commands/cmd_mcp.py` | 2 | AC-2 | Tests bullet 1 (grep check); AC-2 | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/http_lifecycle_errors.py` | 2 | AC-2 | Tests bullet 1 (grep check); AC-2 | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/tool_approval.py` | 2 | AC-2 | Tests bullet 1 (grep check); AC-2 | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/tool_output.py` | 2 | AC-2 | Tests bullet 1 (grep check); AC-2 | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/tool_result_formatter.py` | 2 | AC-2 | Tests bullet 1 (grep check); AC-2 | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/turn_persistence.py` | 2 | AC-2 | Tests bullet 1 (grep check); AC-2 | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/wal_checkpoint_manager.py` | 2 | AC-2 | Tests bullet 1 (grep check); AC-2 | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/shared/retry_helper.py` | 2 | AC-2 | `tests/agent/test_retry_helper.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_secrets_masker.py` | 3 | AC-2, AC-3 | `tests/agent/test_secrets_masker.py` | Confirmed by repository evidence |
| REQ-003 | Constraints | `tests/agent/test_secrets_masker.py` | 3 | AC-2, AC-3 | `tests/agent/test_secrets_masker.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/commands/test_agent_cmd_session.py` | 3 | AC-2, AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-003 | Constraints | `tests/agent/commands/test_agent_cmd_session.py` | 3 | AC-2, AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_resource_shutdown_coordinator.py` | 3 | AC-2 | `tests/agent/test_resource_shutdown_coordinator.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-233250 -->
