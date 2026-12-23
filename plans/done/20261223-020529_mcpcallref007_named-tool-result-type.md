## Goal
- Tool results travel through preparation, execution and round completion as `ToolExecutionResult`, with unchanged persisted rows and LLM-facing text.

## Priority
Low

## Scope
- **In-Scope**: Adopt the existing dataclass in `tool_preparation`, `tool_runner` and `tool_round_completion`; update the tests that build or unpack the tuple; refresh the generated signatures.
- **Out-of-Scope**: Result content, truncation, `tool_result_pairing`; rewriting the dated dead-code table of ADR-019.
- **Dependencies**: The Plan of mcpcallref001 also edits `tool_runner.py` and comes before mcpcallref005. The sessref003 Plan edits `tool_round_completion.py` and two of these test modules.
  - **Depends on**: plans/20261223-020138_mcpcallref005_one-side-effect-predicate.md | phase all | it edits tool_runner.py first
  - **Depends on**: plans/20261223-014640_sessref003_remove-unused-save-many.md | phase all | it rewrites a round-completion test and wording this Plan also touches

## Background
`agent.tool_models.ToolExecutionResult` declares `tc_id, name, args, full_text, is_error, llm_text` and has no user; the adoption planned in 20260611-101022 was never wired.

## Problem
The shape `tuple[str, str, dict, str, bool, str]` is spelled in `tool_runner` and `tool_preparation`, and `tool_round_completion` reads `r[0]`.

## Reason for Change
Positional access breaks silently when a field is added or reordered.

## Implementation Intent
Mechanical type change: construct the dataclass at the three producers and read attributes at the consumers.

## Requirements
- `REQ-001`: `execute_one_tool_call()`, `_recorded_call()` and `_reject()` return `ToolExecutionResult`, and `RoundState` collections are typed with it.
- `REQ-002`: Every tuple index or unpacking of a result is replaced by attribute access, including the `isinstance(resolved, tuple)` check of the replay rejection.
- `REQ-003`: Persisted rows and LLM-facing text do not change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_preparation.py` | Modify `_reject()` and the annotations to use `ToolExecutionResult`, delete the `_PrepFailure` alias, and change `isinstance(resolved, tuple)` to the dataclass. | It produces the tuple. | REQ-001, REQ-002 / AC-1, AC-2 | `_PrepFailure = tuple[...]` (line 68), `_reject` returns a 6-tuple, `isinstance(resolved, tuple)` after `_resolve_replay_call_id` (checked in Step 3) | `tests/agent/test_tool_preparation.py` | Verified |
| `scripts/agent/tool_runner.py` | Modify `execute_one_tool_call`, `_recorded_call` and `_collect_tool_result_msgs` and the `dict[str, tuple]` annotations. | It produces and unpacks the tuple. | REQ-001, REQ-002, REQ-003 / AC-1, AC-3 | Six-field annotations, `error_row` tuple, `for tc_id, name, args, text, is_error, llm_text in results` (checked in Step 3) | `tests/agent/test_tool_runner.py` | Verified |
| `scripts/agent/tool_round_completion.py` | Modify `RoundState` annotations and the two `r[0]` reads. | It reads the tuple by position. | REQ-001, REQ-002 / AC-1 | `if r[0] == tc_id` and `r[0] for r in state.prep_failures` (checked in Step 3) | `tests/agent/test_tool_round_completion.py` | Verified |
| `tests/agent/test_tool_preparation.py` | Modify unpacking and `failures[0][n]` reads to attributes. | They index the tuple. | REQ-002 / AC-2 | `tc_id, name, args, text, is_error, llm_text = failures[0]` (checked in Step 3) | itself | Verified |
| `tests/agent/test_tool_runner.py` | Modify unpacking and `collected[..][n]` reads to attributes. | They index the tuple. | REQ-002 / AC-2 | `collected["c1"][4]` and unpacking of `execute_one_tool_call` (checked in Step 3) | itself | Verified |
| `tests/agent/test_tool_round_completion.py` | Modify the rows the tests build to the dataclass. | They build tuples. | REQ-002 / AC-2 | `RoundState(` with tuple rows (checked in Step 3) | itself | Verified |
| `tests/agent/test_tool_approval_preflight.py` | Modify the unpacking of `execute_one_tool_call()`. | It unpacks the tuple. | REQ-002 / AC-2 | `TestExecuteOneToolCall` cases failed in a scratch-copy trial (checked in Step 3) | itself | Verified |
| `tests/agent/test_repository_gateway.py` | Modify the two unpackings in `TestDenialAuditEndToEnd`. | They unpack the tuple. | REQ-002 / AC-2 | Lines 241 and 298: `cannot unpack non-iterable` in the trial (checked in Step 3) | itself | Verified |
| `tests/integration/test_replay_directive_across_restart.py` | Modify the `failures[0][3]` read. | It indexes the tuple. | REQ-002 / AC-2 | `reason = failures[0][3]` (checked in Step 3) | itself | Verified |
| `registry/manifests/agent_api.yaml` | Modify: regenerate the manifest. | The signatures of `execute_one_tool_call` and `prepare_tool_calls` change. | REQ-001 / AC-4 | Entries with `tuple[str, str, dict, str, bool, str]` and `list[_PrepFailure]` (checked in Step 3) | `tools/generate_reference_table.py --check` | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify: regenerate the guarded block. | It prints the same signatures. | REQ-001 / AC-4 | Rows for `prepare_tool_calls` and `execute_one_tool_call` (checked in Step 3) | `tools/generate_reference_table.py --check` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/tool_models.py` | The dataclass adopted unchanged. | REQ-001 |
| `scripts/agent/tool_result_pairing.py` | Reads only the keys of the collected mapping. | REQ-002 |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Its dated dead-code table names `tool_models.py`; the scan is a record and stays. | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): No six-field tuple annotation remains in the three modules.
- `AC-2` (REQ-002): A replay-directive ambiguity still rejects the call: the rejection object is not treated as a call id.
- `AC-3` (REQ-003): The listed tests pass with only the access syntax changed; asserted texts and rows are identical.
- `AC-4` (REQ-001): The reference-table check passes.

## Tests
- `REQ-002`: `TestPrepareToolCallsReplayDirective::test_ambiguous_match_fails_closed_before_dispatch` covers the `isinstance` change.
- `REQ-003`: existing assertions on texts, rows and flags.

## Documentation Impact
Required: regenerate `docs/23_agent/agent_13_reference-api-generated.md`; no narrative document spells the tuple.

## Assumptions
- The sessref003 Plan edits other lines of `tool_round_completion.py`; ordering after it avoids a textual conflict.
- `agent/tool_models.py` gains production importers, which outdates one row of the ADR-019 scan without changing the policy.
- Overlaps with the mcpcallref001, mcpcallref002, wfref003 and startref/sessref Plans on test modules, `agent_api.yaml` and `agent_13` are on other cases or rows and are compatible; re-run the attribute conversion over any test those Plans add.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_preparation.py` | Modify | Medium | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/tool_runner.py` | Modify | Medium | 10 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/tool_round_completion.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_preparation.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_runner.py` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_round_completion.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_approval_preflight.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_repository_gateway.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_replay_directive_across_restart.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | 66 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low | 39 | High (100% single author) | not applicable (rsynced) |

## Design
- The alias `_PrepFailure` is removed; annotations name `ToolExecutionResult` directly.
- `_resolve_replay_call_id()` returns `str | ToolExecutionResult`. Leaving `isinstance(resolved, tuple)` would pass a rejection object on as the call id, so this line is part of the change.
- `_collect_tool_result_msgs()` reads the attributes into the same local names; `llm_text` is still reassigned locally.
- Consumer scan: trial in a scratch copy of `tests/agent` and `tests/integration` failed exactly in the six test modules listed as targets.
- Module size: `tool_runner.py` 29060 B before the earlier Plans; the change adds an import and a few characters, under the 32768 B gate.

## Implementation steps
1. **Phase 1: Core Logic Implementation**
   - [ ] Change the producers and annotations (REQ-001, REQ-002; `scripts/agent/tool_preparation.py`)
   - [ ] Change the producers and the consumer (REQ-001, REQ-002; `scripts/agent/tool_runner.py`)
   - [ ] Replace the positional reads (REQ-002; `scripts/agent/tool_round_completion.py`)
2. **Phase 2: Tests**
   - [ ] Update the six modules (REQ-002, REQ-003; `tests/agent/test_tool_preparation.py`, `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_round_completion.py`, `tests/agent/test_tool_approval_preflight.py`, `tests/agent/test_repository_gateway.py`, `tests/integration/test_replay_directive_across_restart.py`)
3. **Phase 3: Documentation**
   - [ ] Run the generator (REQ-001; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`)
4. **Phase 4: Deployment & Verification**
   - [ ] Run the validation plan (REQ-001 to REQ-003)
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push (user decision)

### Release units
**Unit**: result type | **Phases**: 1, 2 | **Reason**: phase 1 breaks every test that indexes the tuple until phase 2.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Six test modules | Unit/Integration | `uv run pytest tests/agent/test_tool_runner.py tests/agent/test_tool_preparation.py tests/agent/test_tool_round_completion.py tests/agent/test_tool_approval_preflight.py tests/agent/test_repository_gateway.py tests/integration/test_replay_directive_across_restart.py` | All pass | 276 passed |
| Generated reference | Check | `uv run python tools/generate_reference_table.py --check` | No drift | Not run at plan time; run after regeneration |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A consumer that indexes a result remains → **Mitigation**: mypy reports indexing of the dataclass; `rg` for `[0]` on result names in the three modules
- **Risk**: A test double still supplies a tuple → **Mitigation**: run the full `tests/agent` and `tests/integration` suites

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Adopt the dataclass in the three modules | Completed | — | 20261223-174207 |  |
| 2 | Switch the tests to attribute access | Completed | — | 20261223-174207 |  |
| 3 | Regenerate the reference artifacts | Completed | — | 20261223-174207 |  |
| 4 | Verify and hand off deployment | Completed | — | — | deployed to /opt/llm at 23ac5565c (binaries rebuilt, agent restarted, all MCP health checks ok) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-094611_01_scripts_agent_tool_preparation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094611_02_scripts_agent_tool_runner.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094611_03_scripts_agent_tool_round_completion.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094611_07_tests_agent_test_tool_approval_preflight.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-094611_08_tests_agent_test_repository_gateway.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-094611_09_tests_integration_test_replay_directive_across_restart.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-094611_10_registry_manifests_agent_api.yaml.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-094611_11_docs_23_agent_agent_13_reference-api-generated.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003815_mcpcallref007_named-tool-result-type.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-020529
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/tool_preparation.py`, `scripts/agent/tool_runner.py`, `scripts/agent/tool_round_completion.py`, `tests/agent/test_tool_preparation.py`, `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_round_completion.py`, `tests/agent/test_tool_approval_preflight.py`, `tests/agent/test_repository_gateway.py`, `tests/integration/test_replay_directive_across_restart.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: return the dataclass | `scripts/agent/tool_preparation.py` | 1 | AC-1, AC-2 | `tests/agent/test_tool_preparation.py` | Explicit in issue |
| REQ-002 | Required Changes: attribute access | `scripts/agent/tool_preparation.py` | 1 | AC-1, AC-2 | `tests/agent/test_tool_preparation.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes: return the dataclass | `scripts/agent/tool_runner.py` | 1 | AC-1, AC-3 | `tests/agent/test_tool_runner.py` | Explicit in issue |
| REQ-002 | Required Changes: attribute access | `scripts/agent/tool_runner.py` | 1 | AC-1, AC-3 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-003 | Constraints: unchanged rows and text | `scripts/agent/tool_runner.py` | 1 | AC-1, AC-3 | `tests/agent/test_tool_runner.py` | Explicit in issue |
| REQ-001 | Required Changes: return the dataclass | `scripts/agent/tool_round_completion.py` | 1 | AC-1 | `tests/agent/test_tool_round_completion.py` | Explicit in issue |
| REQ-002 | Required Changes: attribute access | `scripts/agent/tool_round_completion.py` | 1 | AC-1 | `tests/agent/test_tool_round_completion.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes: attribute access | `tests/agent/test_tool_preparation.py` | 2 | AC-2 | `tests/agent/test_tool_preparation.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes: attribute access | `tests/agent/test_tool_runner.py` | 2 | AC-2 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes: attribute access | `tests/agent/test_tool_round_completion.py` | 2 | AC-2 | `tests/agent/test_tool_round_completion.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes: attribute access | `tests/agent/test_tool_approval_preflight.py` | 2 | AC-2 | `tests/agent/test_tool_approval_preflight.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes: attribute access | `tests/agent/test_repository_gateway.py` | 2 | AC-2 | `tests/agent/test_repository_gateway.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes: attribute access | `tests/integration/test_replay_directive_across_restart.py` | 2 | AC-2 | `tests/integration/test_replay_directive_across_restart.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes: return the dataclass | `registry/manifests/agent_api.yaml` | 3 | AC-4 | Runner and preparation tests | Explicit in issue |
| REQ-001 | Required Changes: return the dataclass | `docs/23_agent/agent_13_reference-api-generated.md` | 3 | AC-4 | Runner and preparation tests | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-094611 -->
