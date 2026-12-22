## Goal
Scope `created_epoch_for`'s no-new-handle claim to the function and name the handle it reuses, so the docstring states the process-level handle shape accurately under the single-handle decision recorded by `plans/done/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md`.

## Priority
Low

## Scope
- **In-Scope**: `scripts/mcp_servers/control_api.py` — `created_epoch_for` docstring (`:120-126`); one paragraph rewrite that scopes the claim to the function, names the reused handle (`_control_store`), and identifies it as the dispatcher's process handle injected by `run_http`.
- **Out-of-Scope**: the handle-count decision itself, already resolved and owned by `plans/done/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md` (Frozen, the Issue's Out of Scope); `configure_control` signature; the `control_api` module docstring rewrite, which 002 already owns — this Plan adds only the naming detail to the paragraph 002 produces; no test changes.
- **Dependencies**: `plans/done/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md` (Frozen) — the wording here is written after 002 lands and must match its single-handle rule; `issues/done/20261214-174013_mcpsrvrev013_correct-size-gate-docstrings.md` (landed) — precedent for a docstring-claim correction as its own small item.

## Background
Verified at current source (Step 2):
- `scripts/mcp_servers/control_api.py:120-126`: `created_epoch_for` docstring says the value is read "through the store handle this module already opens" and "It never opens a second store handle." At HEAD the module does open its own handle via `configure_control` (`:87` `open_dedup_store`), so "never opens a second store handle" is a process-level claim that contradicts the measured `store_handles=2`; the function-level truth is narrower — it reuses the module's `_control_store` and never opens a handle of its own. The Issue is correct.
- Adversarial correction (absorption): `plans/done/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md` (Frozen, memo order before this Plan) already rewrites this docstring, together with the module docstring, to state that the module reads through the handle injected by `run_http` and never opens a store handle. Under that route the process-level claim becomes true and the unscoped sentence disappears, so the Issue's Acceptance Criterion is satisfied by 002 alone. What 002's recorded wording does not yet do is the Issue's Required Change: name the reused handle (`_control_store`) as the handle the function reuses. This Plan is therefore a wording addendum to 002's docstring row, not an independent rewrite: implement on top of the paragraph 002 produces.
- Constraint reconciliation: the Issue's Required Change says "names both process handles", which cannot hold literally once 002 collapses the process to one handle. The Issue's own Constraint anticipates this and requires wording that survives either outcome; the surviving form names one handle by its origin — the dispatcher's handle injected into the module by `run_http` and held as `_control_store` — and scopes "never opens a handle" to the module and the function. Recorded as this Plan's decision (no `Needs confirmation` marker in the Issue; Unresolved Questions none).
- Pins: no test pins the docstring wording (`rg "second store handle" tests/ docs/ scripts/` finds only the source line `scripts/mcp_servers/control_api.py:125`); the module docstring phrase "never imports `mcp_servers.server` or `mcp_servers.dispatch`" (`:9-10`) stays true because the handle arrives as a parameter (002) and stays true regardless of this wording change.
- Coverage: `scripts/` changes, so the diff-cover gate runs per `rules/toolchain.md` section 7. The docstring line executes when `created_epoch_for` is called, which `tests/mcp_servers/test_call_state_api.py:397-398` already exercises, so the changed lines are expected to stay covered; no new test (the Issue's Testing Expectations are none).
- Import contract: no change; `lint-imports` reports 10 contracts KEPT at HEAD.
- Path A: 1 target row.

## Problem
A locally-true sentence is written as a process-level guarantee; at HEAD it is false against the measured dual handle and can hide the dual-handle question during future review.

## Reason for Change
Docstring claims should be scoped to what they assert; the repository tracks claim drift as its own failure mode (precedent: mcpsrvrev013).

## Implementation Intent
- Recorded decision: the handle-count decision is not reopened here; it is already frozen by 002 (single injected handle). This Plan fixes only the scope and naming of the claim.
- Final wording shape (written after 002 lands, as an addendum to the paragraph 002 produces): the function reads through the process's single dedup store handle — the dispatcher's handle injected into the module by `run_http` and held as `_control_store` — and opens no handle of its own. This names the reused handle, keeps the claim scoped to the function and the module, and remains true if the owner overrides 002 to keep two handles (then the sentence reads: the function reuses the module's handle and never opens a third one) — the surviving-wording requirement from the Issue's Constraint.
- No behavior change, no symbol change.

## Requirements
- `REQ-001`: `created_epoch_for`'s docstring scopes the no-new-handle claim to the function (it reuses the module's handle, it does not open one) rather than asserting a process-level guarantee.
- `REQ-002`: The docstring names the reused handle (`_control_store`) and identifies its origin as the process handle injected by `run_http` under 002's frozen route.
- `REQ-003`: The wording survives either outcome of the handle-count decision (single injected handle per 002, or two handles under an owner override).
- `REQ-004`: No behavior change; static checks (ruff, `check_docstrings.py`) stay clean; the module docstring's import-boundary sentence stays intact.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/control_api.py` | Modify: `created_epoch_for` docstring rewritten as a wording addendum to the paragraph produced by 002 — scoped claim, names `_control_store`, names its injected origin | REQ-001; REQ-002; REQ-003; REQ-004 | REQ-001; REQ-002; REQ-003; REQ-004 | `scripts/mcp_servers/control_api.py:120-126` (current unscoped claim), `:87` (`configure_control` opens the second handle at HEAD), `:9-10` (import-boundary sentence) (checked in Step 2) | `tests/mcp_servers/test_call_state_api.py:397-398` (executes the docstring on the covered call path) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `plans/done/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md` | Frozen; owns the module docstring and `created_epoch_for` rewrite and the single-handle rule; this Plan's wording must match what 002 produces | REQ-002; REQ-003 |
| `scripts/mcp_servers/dispatch.py` | `dedup_store_and_config()` (`:255-262`) is the handle origin named in the wording (reference only, no change) | REQ-002 |
| `issues/done/20261214-174013_mcpsrvrev013_correct-size-gate-docstrings.md` | Precedent for a docstring-claim correction as its own small item | Background |

## Acceptance Criteria
- AC-1 (REQ-001): the docstring claims only what the function does (reuses the module's handle, opens none); no unscoped process-level sentence remains.
- AC-2 (REQ-002): the docstring names `_control_store` and states the handle is the process handle injected by `run_http` (per 002).
- AC-3 (REQ-003): the wording remains true under 002's single-handle route and under a two-handle override; recorded in Implementation Intent.
- AC-4 (REQ-004): no executable line changes; ruff and `check_docstrings.py` clean; the import-boundary sentence unchanged; no pin broken.

## Tests
- No new test (the Issue's Testing Expectations are none).
- Fast validation gates for the changed file: ruff and `check_docstrings.py`.
- diff-cover: a `scripts/` Python file changes, so the gate runs per `rules/toolchain.md` section 7; the changed docstring lines execute on the `created_epoch_for` call path already exercised by `tests/mcp_servers/test_call_state_api.py:397-398`, so they are expected to remain covered. If the gate reports them uncovered, that is reported rather than suppressed.
- No full-suite run.

## Documentation Impact
Docstring only; no `docs/` page change. `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:84` (one connection per `DedupStore` instance) stays accurate. No docs page pins the wording and no test pins it (checked in Step 2). The single-handle rule itself is recorded by 002, not duplicated here.

## Assumptions
- "Names both process handles" is read through the Issue's own Constraint as naming the reused handle and its origin; once 002 lands there is one process handle, so a literal two-handle naming is impossible under the frozen route.
- This Plan is executed after 002 in memo order and edits the paragraph 002 wrote, so no duplicate rewrite occurs.
- If the owner overrides 002's route (two handles kept), this Plan's wording shape from Implementation Intent applies unchanged and 002's docstring row must also be re-checked; this Plan does not pre-implement that alternative.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether a function docstring should carry the process-level handle shape at all, or only the function-local fact and leave the process statement to the module docstring (which 002 owns) | No recorded convention in this repository splitting claims between module and function docstrings | Owner decision. Recommended: function docstring states the function-local fact and names `_control_store` with its injected origin in one clause, process-level statement stays in the module docstring per 002 (this Plan's choice); override: full process statement inside the function docstring, which duplicates the module docstring | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/control_api.py` | Modify | Low: docstring only, no behavior change | 2 | High (100% single author) | not applicable (rsynced) |

## Design
- Path A (1 row): one docstring paragraph. No symbol, contract, or behavior change.
- Post-freeze overlap judgment (Step 8b): `scripts/mcp_servers/control_api.py` is also targeted by `plans/done/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md` — **compatible by construction**: 002 rewrites the module docstring and `created_epoch_for`, and this Plan is the naming addendum executed on top of 002's output in memo order (002, then this Plan). Implementing this Plan before 002 would rewrite the same paragraph twice; the memo-order note in Implementation Intent prevents that. `tests/mcp_servers/test_call_state_api.py` is also targeted by 002 (handle-count tests) — no conflict, this Plan adds no test.
- Import graph: no change; `lint-imports` reports 10 contracts KEPT at HEAD.
- Consumer scan: no test reads the docstrings; the phrase "second store handle" appears only in the source line being rewritten.
- Predictable fallout: none beyond the text; the coverage expectation is recorded in Tests.

## Implementation steps
1. **Phase 1: Docstring wording (after 002 lands)**
   - [ ] Rewrite the `created_epoch_for` docstring in `scripts/mcp_servers/control_api.py` as the scoped, handle-naming paragraph described in Implementation Intent, on top of the wording 002 produced (REQ-001; REQ-002; REQ-003).
2. **Phase 2: Verification**
   - [ ] Run the fast validation gates for the changed file (ruff, `check_docstrings.py`) and the diff-cover run described in Tests (REQ-004; `scripts/mcp_servers/control_api.py`).
3. **Phase 3: Deployment**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate). No runtime behavior changes, so no service restart is required by this Plan.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/control_api.py` | Static checks | `git add -N scripts/mcp_servers/control_api.py && uv run python tools/run_validation_gates.py` | ruff clean; `uv run python tools/check_docstrings.py` reports no new violation; the claim is function-scoped and names `_control_store` with its injected origin |
| `scripts/mcp_servers/control_api.py` (coverage) | Gate run | `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` | `diff-cover` reaches `--fail-under=90` on the changed docstring lines (executed on the `created_epoch_for` call path) |
| Wording consistency with 002 | Read check | compare `created_epoch_for` and the module docstring after 002 lands | AC-2 and AC-3 satisfied; no contradiction between the two docstrings |

## Risks
- **Risk**: the wording can contradict 002's module docstring if the two are written independently → **Mitigation**: memo-order execution is recorded in Design; this Plan adds only the naming clause to 002's paragraph, and the validation plan includes the consistency read check.
- **Risk**: under an owner override of 002 (two handles kept), a wording that names a single injected handle becomes false → **Mitigation**: the surviving-wording shape in Implementation Intent states the function-local fact and describes the handle by origin, which remains true under either outcome; the override path is recorded in Assumptions.
- **Risk**: docstring claims have no test pin, so future drift can recur → **Mitigation**: accepted limitation; the Issue's Testing Expectations are none, and `check_docstrings.py` keeps the docstring shape valid.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | `created_epoch_for` docstring wording addendum | Completed | — | 20261222-162754 |  |
| 2 | Fast gates and coverage expectation | Completed | — | 20261222-162754 |  |
| 3 | Deploy hand-off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-110740_01_scripts_mcp_servers_control_api.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261221-035106_mcpstartrev005_control-handle-docstring-claim.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-140325
- **Evidence revision**: c41e54eacbf2affc772215d858f745ac8da3ed32
- **Related target files**: `scripts/mcp_servers/control_api.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; `scripts/mcp_servers/control_api.py:120-126` verified in Step 2 | `scripts/mcp_servers/control_api.py` | Phase 1 | AC-1 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-002 | Implementation Intent (name the reused handle, reference the dispatcher's handle); `scripts/mcp_servers/control_api.py:87`, `tests/mcp_servers/test_call_state_api.py:397-398` | `scripts/mcp_servers/control_api.py` | Phase 1 | AC-2 | Validation plan rows 1 and 3 | Confirmed by repository evidence |
| REQ-003 | Constraints (wording must survive either outcome); `plans/done/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md` | `scripts/mcp_servers/control_api.py` | Phase 1 | AC-3 | Validation plan row 3 | Confirmed by repository evidence |
| REQ-004 | Constraints + Documentation Impact + Testing Expectations; no wording pins (`rg "second store handle" tests/` empty) | `scripts/mcp_servers/control_api.py` | Phase 1, Phase 2 | AC-4 | Validation plan rows 1 and 2 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-110740 -->
