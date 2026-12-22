## Goal
- Make the tool round's declared-order guarantee single-owner: delete the flatten/sort/return work in `_execute_with_dag` (and the helper accumulations that exist only to feed it), and make the tests observe results through `collected` instead of the discarded return value, with declared-order coverage held in the round-completion test module.

## Priority
Low

## Scope
- **In-Scope**: `_execute_with_dag` in `scripts/agent/tool_runner.py` (sort, flatten consumption, and return value removed; returns `None`; docstring names the persistence ordering owner); the `list[Any]` accumulations in `_run_plan_batches` and `_run_group_calls` and the `call_order` map in `_execute_with_dag` that have no consumer once the sort is gone; the `typing.Any` import in `scripts/agent/tool_runner.py` (becomes unused, trimmed); the 21 return-value reader call sites in `tests/agent/test_tool_runner.py` rewritten to read `collected`; the ordering pins removed from `tests/agent/test_tool_runner.py` and held in `tests/agent/test_tool_round_completion.py`.
- **Out-of-Scope**: the merge algorithm itself (`_merge_in_declared_order`); DAG scheduling semantics and `build_execution_groups()`; `_recorded_call`'s return shape (still the row producer that inserts into `collected`, and still read by tests that call it directly); `execute_all_tool_calls`'s docstring (its "original order" statement is about the persisted round, which stays true); documentation (`docs/` already attributes the ordering guarantee to the round — see Documentation Impact).
- **Dependencies**: `N/A: none` — the predecessor Issue named in Background is landed, so it is the reason this Issue exists, not an ordering dependency.

## Background
Verified at current source (Step 2):
- `scripts/agent/tool_runner.py:654` calls `await _execute_with_dag(...)` with no assignment; `_execute_with_dag` ends with `results.sort(key=lambda r: call_order.get(r[0], 0))` (`:588`) and `return results` (`:601`). The Issue is correct.
- The persistence owner is `scripts/agent/tool_round_completion.py:105` `complete_round`, which merges via `_merge_in_declared_order(tool_calls, [*state.collected.values(), *state.prep_failures])`; the merge re-establishes declared order regardless of `collected` insertion order (`:34-58`) (checked in Step 2).
- Consumer scan: `rg` finds return-value reads only in `tests/agent/test_tool_runner.py` (checked in Step 2). Production has no reader.
- Adversarial correction to the Issue's scope size: the tests do not merely "pin a value" in the ordering assertions — 21 call sites in `tests/agent/test_tool_runner.py` read the return value (list-length, error-row, marker, and pairing assertions), of which 14 pass `collected={}` inline and must introduce a local dict to observe results at all. Order-dependent assertions exist at `:524-525`, `:1009-1012`, `:1210`, `:3395` (feeds `_collect_tool_result_msgs`). The Issue's Required Changes (relocate ordering assertions) understates the rewrite; the deletion route is only viable if all 21 reader sites are converted to `collected` reads.
- Adversarial correction to the Issue's Acceptance Criterion "Round-completion tests assert declared order": that criterion is already satisfied today by `tests/agent/test_tool_round_completion.py:44-82`, including out-of-order inputs (`:78-79`). So relocation means removal plus retained existing coverage, not a new duplicate assertion (recorded decision, owner override option in Unknowns).
- Helper-consumer check: `_run_plan_batches` (`:515-552`) and `_run_group_calls` (`:187-210`) return lists consumed only by the runner's sort; no test calls them directly (only a prose comment reference at `tests/agent/test_tool_runner.py:1387`). Under the deletion route their accumulations and annotations become dead, so they are in scope.
- Adversarial correction (Step 3a, this pass): `call_order = {pc.call_id: i ...}` (`scripts/agent/tool_runner.py:597`) has no reader except the sort (`:599`), so it is dead once the sort goes and is deleted in the same step; the line numbers of the sort and the return are now `:599` and `:614`, and the 21 reader sites were re-counted at current source (same lines).
- Import consequence: `typing.Any` in `scripts/agent/tool_runner.py:17` is used only by the three `list[Any]` annotations and locals (`:194` `:200` `:522` `:527`); removing them leaves an unused import that ruff flags (checked in Step 2).
- Documentation: `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md:75` already states the ordering guarantee as a property of the round (`history and the saved batch hold exactly one role='tool' row per declared call, in the original call order`), consistent with deletion; `docs/23_agent/agent_13_reference-api-generated.md:254` lists only the public `execute_all_tool_calls` (private helpers are not generated), so the Issue's "Documentation Impact: None expected" holds (checked in Step 2).
- Path A: 3 target rows (≤3-file threshold), no docs row.

## Problem
Two modules implement "declared order" while only one owns the durable guarantee. The runner's sort produces a value no production path consumes, and the tests pin that value, so a maintainer reading the runner would conclude the runner decides persisted order. The helper accumulations exist only to make that unused value possible.

## Reason for Change
Single-owner clarity on the ordering contract is this repository's recurring architecture rule; code whose result nothing reads is deletion-first material, and the ordering guarantee is already proven in the owning module's tests.

## Implementation Intent
Recorded decisions (recommendations; owner may override — see Unknowns):
- Deletion route (the Issue's AI Implementation Instruction): `_execute_with_dag` returns `None`, keeps all scheduling/serialization behavior it currently performs (plan build, dispatch, logging, stats recording — behavior unchanged), and its docstring states that persisted declared order is owned by `complete_round`. The alternative — making the production path consume the returned list — is rejected because it moves ownership away from the module that already proves it and would require `complete_round` to stop re-merging.
- Helpers return `None` as well, since their accumulated lists have no consumer after the sort is removed; no test calls them directly, so no test rewrite is caused by the helper change itself.
- Tests read results through `collected`, keyed by call id, preserving each test's original intent (error-row markers, guard-trip counts, pairing). Order-sensitive assertions that no longer have a production basis are removed from the runner module; declared-order coverage stays in the round-completion module where it already exists.

## Requirements
- `REQ-001`: `_execute_with_dag` performs no ordering work (the sort and its `call_order` map are deleted) and returns nothing; its docstring states that persisted declared order is owned by `complete_round`. `_run_plan_batches` and `_run_group_calls` no longer accumulate a list for an unused return.
- `REQ-002`: The declared-order persistence guarantee is unchanged and still proven by the round-completion tests; `state.collected` insertion semantics are unchanged (rows are still produced by `_recorded_call` and inserted by the same code path).
- `REQ-003`: Every test that previously read the return value observes results through `collected`; no assertion depends on the runner producing declared order.
- `REQ-004`: Declared-order coverage remains asserted in `tests/agent/test_tool_round_completion.py` (existing pins, out-of-order input case included); `tests/agent/test_tool_runner.py` keeps no ordering pin.
- `REQ-005`: Static checks stay clean after the change, including the `typing.Any` import trim.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_runner.py` | Modify: remove the sort and the returned list from `_execute_with_dag` (returns `None`), make `_run_plan_batches` and `_run_group_calls` return `None`, add the docstring ownership sentence, trim the now-unused `typing.Any` import; delete the `call_order` map that only the sort reads | REQ-001; REQ-005; the unused return is the issue's deletion-first target | REQ-001; REQ-005 | `scripts/agent/tool_runner.py:597` `:599` `:614` call_order/sort/return; no consumer at the production call site `:654`; helper annotations `:194` `:522`; import `:17` (checked in Step 2) | `tests/agent/test_tool_runner.py` | Verified |
| `tests/agent/test_tool_runner.py` | Modify: convert the 21 return-value reader sites to `collected` reads (14 need a local `collected` dict), remove the runner-side ordering assertions | REQ-003; the tests are the only current readers of the value being removed | REQ-003 | 21 reader sites enumerated in Step 2 (`:337` `:443` `:491` `:519` `:1004` `:1204` `:2564` `:2589` `:2616` `:2635` `:2684` `:2780` `:2797` `:2811` `:2825` `:2904` `:2932` `:2952` `:3172` `:3188` `:3394`); order-dependent assertions `:524-525` `:1009-1012` `:1210` `:3395` | itself | Verified |
| `tests/agent/test_tool_round_completion.py` | Keep and confirm: existing declared-order pins are the relocated coverage; add one pin only if the owner chooses the add route (UNK-01) | REQ-004; the owning module already proves the guarantee, so relocation is by removal | REQ-004 | `tests/agent/test_tool_round_completion.py:44-82` (out-of-order case `:78-79`) (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/tool_round_completion.py` | The ordering owner: `_merge_in_declared_order` (`:34-58`) and the `complete_round` merge call (`:105`); not modified | REQ-002; REQ-004 |
| `scripts/agent/tool_preparation.py` | Its docstrings (`:332` `:371`) already state that `complete_round` re-establishes declared order — they must stay consistent with the runner docstring wording | REQ-001 |
| `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` | Confirms the docs already describe ordering as a round property (`:75`), so no docs row is needed | REQ-002; Documentation Impact |

## Acceptance Criteria
- AC-1 (REQ-001): `rg` over `scripts/agent/tool_runner.py` shows no `return results` from `_execute_with_dag` and no `list[Any]` accumulation; the docstring names `complete_round` as the persisted-order owner.
- AC-2 (REQ-002): round-completion tests still prove declared order, including out-of-order `collected` inputs; `collected` insertion behavior is untouched.
- AC-3 (REQ-003): `tests/agent/test_tool_runner.py` passes with all 21 reader sites converted; no assertion reads a returned list.
- AC-4 (REQ-004): `tests/agent/test_tool_round_completion.py` passes unchanged (or with the one added pin under the UNK-01 override); `tests/agent/test_tool_runner.py` contains no ordering assertion.
- AC-5 (REQ-005): ruff clean including the trimmed import; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding.

## Tests
- REQ-003: targeted pytest on `tests/agent/test_tool_runner.py` (rewritten reader sites) and `tests/agent/test_tool_round_completion.py` (existing pins, unchanged). No full-suite run.
- REQ-005: fast validation gates for the changed files.
- diff-cover convention: `scripts/` rows change, so changed lines must reach `--fail-under=90` per `rules/toolchain.md` section 7. This change is deletion-only on the `scripts/` side; the rewritten `tests/agent/test_tool_runner.py` assertions are the covering tests for the surviving exercised lines, and no new `scripts/` behavior is added.

## Documentation Impact
None: `docs/` already states the ordering guarantee as a property of the round (`agent_06_01` `:75`) and the generated API reference contains only the public `execute_all_tool_calls` row (`agent_13_reference-api-generated.md:254`), which is unchanged. No docs row, no test pins the wording.

## Assumptions
- Post-freeze overlap judgment (Step 8b): `scripts/agent/tool_runner.py` and `tests/agent/test_tool_runner.py` are also targeted by plans `20261221-110131` (Mcpcallrev002, tool-result log emitter), `20261221-111717` (Mcpcallrev004, derived guard stop reason), and `20261221-112226` (Mcpcallrev005, stale docstring citations) — **compatible** with all three. Mcpcallrev002 changes only `_emit_tool_result` (log line content) and the shared length constant in `agent.tool_result_audit`; Mcpcallrev004 reads guard activation at the two trip breaks and changes the `finish()` label; Mcpcallrev005 changes only `_recorded_call`'s docstring citation text. This Plan changes `_execute_with_dag` and its two helpers plus the reader test sites. Different functions in the same module and different test classes (`TestLongResultDisplay` versus the reader tests), no shared symbol — the guard-trip breaks Mcpcallrev004 reads and the row-producing `_recorded_call` Mcpcallrev005 cites are both preserved by this Plan — no contradiction; either order of implementation leaves the other's design intact.
- Deletion route is the recorded decision (the Issue's AI Implementation Instruction); the owner-kept-order alternative is recorded in Unknowns.
- Relocation-by-removal is sufficient because the ordering guarantee is already pinned in the owning test module; the add-a-pin route is recorded in Unknowns (UNK-01).
- Test intent preservation assumes the row shape stored in `collected` is identical to the row previously returned, which Step 2 confirms (`_recorded_call` returns the row it also inserts).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether the runner-side ordering assertions are deleted (coverage already exists in the owning module) or relocated as a new end-to-end `complete_round` ordering pin | No recorded preference on whether existing merge-level pins satisfy the Issue's "relocated" wording | Owner decision. Recommended: delete the runner-side ordering pin and rely on the existing pins at `tests/agent/test_tool_round_completion.py:44-82`; override: add one end-to-end `complete_round` pin asserting persisted order from out-of-order `collected` | False |
| UNK-02 | Whether `_run_plan_batches` and `_run_group_calls` are converted to `None`-returning (the Issue names them as targets) or keep returning their lists purely so tests can read them | No recorded preference; keeping them returning would preserve the current test shape while leaving the same unused-value problem in the helpers | Owner decision. Recommended: convert to `None` and read through `collected` (the Issue's single-owner intent); override: keep helper returns and rewrite only `_execute_with_dag`, which leaves `collected` reads still required by the 14 inline-`collected={}` sites | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_runner.py` | Modify | Low: three internal helpers, single public entry point, no consumer of the removed value | 7 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_runner.py` | Modify | Medium: 21 test sites rewritten in one module | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_round_completion.py` | Modify | Low: existing pins, no source dependency | 3 | High (100% single author) | not applicable (rsynced) |

## Design
- Path A direct verification (3 rows): no new module, no new import edge, no public API change. `scripts/agent/tool_runner.py` keeps its single importer (`scripts/agent/llm_turn_runner.py` uses `execute_all_tool_calls`, unaffected). No import-layer contract change; `lint-imports` reports 10 contracts KEPT at HEAD.
- Ownership: declared order becomes a single-owner contract held by `agent.tool_round_completion` (`_merge_in_declared_order`); the runner's docstring states it rather than implementing it. `agent.tool_preparation` docstrings already point at the same owner (`:332` `:371`), so the three modules agree in text after this change.
- Consumer scan (`rg`, Step 2): `_execute_with_dag` — production call site has no assignment; test reads are in scope. `_run_plan_batches` / `_run_group_calls` — called only inside the same module; no test invokes them directly (prose comment at `tests/agent/test_tool_runner.py:1387`). `_recorded_call` — unchanged, still the row producer. No symbol renamed or removed.
- Predictable fallout: `typing.Any` becomes unused (ruff F401) — recorded as a target change. No docs pins, no baseline rows change. Test-count parity is preserved: no test is deleted except the ordering assertion inside `test_results_sorted_to_original_call_order`, which becomes a `collected` key assertion under the deletion route or is removed under UNK-01's recommended branch; the module's other 20 reader tests stay.

## Implementation steps
1. **Phase 1: Deletion in the runner**
   - [ ] Remove the sort and the returned list from `_execute_with_dag`, convert the helper accumulations to `None` returns, add the docstring ownership sentence, trim the unused `typing.Any` import (REQ-001; REQ-005; `scripts/agent/tool_runner.py`).
2. **Phase 2: Test rewrite**
   - [ ] Convert the 21 return-value reader sites to `collected` reads (introduce a local dict where the call passes `collected={}`), remove the runner-side ordering assertions (REQ-003; `tests/agent/test_tool_runner.py`).
   - [ ] Confirm the round-completion ordering pins stay green; add the end-to-end pin only if the owner selects the UNK-01 override (REQ-004; `tests/agent/test_tool_round_completion.py`).
3. **Phase 3: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run the targeted pytest set in Tests and the fast validation gates for the changed files, including the mypy form named by AC-5 (REQ-003; REQ-004; REQ-005; all target files).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/test_tool_runner.py` | Unit (self, rewritten sites) | `uv run pytest tests/agent/test_tool_runner.py` | All reader sites pass reading `collected`; no ordering assertion remains |
| `tests/agent/test_tool_round_completion.py` | Unit (existing pins) | `uv run pytest tests/agent/test_tool_round_completion.py` | Declared-order pins green, including the out-of-order input case |
| `scripts/agent/tool_runner.py` | Static checks | `uv run python tools/run_validation_gates.py` | ruff clean (trimmed import); `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding; diff-cover reaches `--fail-under=90` on changed `scripts/` lines |

## Risks
- **Risk**: converting order-sensitive assertions into `collected` key lookups can silently turn an ordering test into an existence test → **Mitigation**: each rewritten site keeps its original assertion target (row shape, error marker, guard-trip count); ordering coverage is not moved into the runner but kept in the owning module (REQ-004).
- **Risk**: the 14 inline `collected={}` sites need a local dict, so a mistyped call id could make a test pass vacuously → **Mitigation**: assert on the specific key that the test's prepared call id produces; the pytest run is the check.
- **Risk**: a future caller may legitimately want an ordered result list from the runner → **Mitigation**: the docstring names the owner, so a caller must go through `complete_round`; the plan does not claim ordering is unavailable, only that it is not the runner's responsibility.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Runner deletion (sort/return, helper accumulations, import trim) | Completed | — | 20261222-201035 |  |
| 2 | Test reader sites rewritten to `collected`; ordering pins held in round-completion module | Completed | — | 20261222-201035 |  |
| 3 | Deploy hand-off and targeted verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-171501_1_scripts_agent_tool_runner.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-171501_3_tests_agent_test_tool_round_completion.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-025651_mcpcallrev003_discarded-dag-order.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-111017
- **Evidence revision**: c41e54eacbf2affc772215d858f745ac8da3ed32
- **Related target files**: `scripts/agent/tool_runner.py`, `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_round_completion.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; no-assignment call site verified at `scripts/agent/tool_runner.py:654`, sort/return at `:588` `:601`, helper annotations `:194` `:522` | `scripts/agent/tool_runner.py` | Phase 1 | AC-1 | Validation plan row 3 | Confirmed by repository evidence |
| REQ-002 | Constraints; owner verified at `scripts/agent/tool_round_completion.py:34-58` `:105` | `tests/agent/test_tool_round_completion.py` | Phase 2 | AC-2 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-003 | Required Changes + Testing Expectations; 21 reader sites enumerated in Step 2 (issue states only ordering pins — scope understated, corrected in Background) | `tests/agent/test_tool_runner.py` | Phase 2 | AC-3 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria; existing pins verified at `tests/agent/test_tool_round_completion.py:44-82` | `tests/agent/test_tool_round_completion.py` | Phase 2 | AC-4 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-005 | Constraints (no behavior change) + toolchain gates; unused-import consequence verified at `scripts/agent/tool_runner.py:17` | `scripts/agent/tool_runner.py` | Phase 1 | AC-5 | Validation plan row 3 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-171501 -->
