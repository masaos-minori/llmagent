## Goal
- Replace the `assert` + `nosec B101` waiver validating the non-empty-stages invariant in `WorkflowDef.__post_init__` with an explicit typed raise (`ValueError`), so the invariant survives `python -O`, uses an explicit-exception posture consistent with sibling model packages and `skills/DESIGN.md`, and the test pin moves to the new type.

## Priority
Low

## Scope
- **In-Scope**: the `__post_init__` raise replacement in `scripts/agent/workflow/models.py`; deletion of the `nosec` waiver; the `pytest.raises` pin update in `tests/agent/workflow/test_workflow_models.py`.
- **Out-of-Scope**: the loader's own validation chain (settled by the landed flowrev014 plan and issue, archived); other packages' asserts; the unrelated `nosec B608` waiver in `scripts/agent/workflow/tool_call_state_ops.py` (different finding class, see Assumptions).
- **Dependencies**: the landed wfaudit013 issue (archived, `issues/done/`) — the rejected-assert precedent; the landed flowrev014 issue and plan (archived) — loader validation ownership. No `Depends on` bullet: both already landed.

## Background
`scripts/agent/workflow/models.py` line 132: `assert self.stages, "WorkflowDef requires at least one stage"  # nosec B101 — ...`. `tests/agent/workflow/test_workflow_models.py` line 130 pins `pytest.raises(AssertionError)` (`test_empty_stages_raises_assertion`). Sibling dataclasses validate in `__post_init__` with explicit raises (`scripts/agent/memory/models.py` raises `ValueError` at lines 26/30/81). `skills/DESIGN.md` line 219 requires explicit exceptions instead of `assert` in business logic. The loader already raises `WorkflowLoadError("'stages' must be a non-empty list")` before constructing `WorkflowDef` (`scripts/agent/workflow/workflow_loader.py` lines 129-130, construction at line 207 outside any catching `try`), so today the model assert only fires for direct constructions (tests).

## Problem
The invariant check vanishes under `python -O`, and `AssertionError` sits outside the workflow package's typed error vocabulary — the same posture wfaudit013 rejected for the adapter. The `nosec B101` waiver is standing although bandit's CI gate (medium+) never reports B101.

## Reason for Change
Convention consistency on a model boundary sibling packages already implement explicitly; it removes the workflow package's only `nosec B101` waiver before a future assert audit re-flags it.

## Implementation Intent
Replace the assert with `raise ValueError("WorkflowDef requires at least one stage")` (same message), delete the `nosec` waiver and its trailing comment, and change the test pin to `pytest.raises(ValueError)` (renaming the test method to match the new type).

## Requirements
- `REQ-001`: `WorkflowDef.__post_init__` raises `ValueError` with the same message when `stages` is empty; no `assert` and no `nosec` token remain in `scripts/agent/workflow/models.py`.
- `REQ-002`: Construction behavior for non-empty stages is unchanged (no imports added; loader path never reaches the raise because it validates first).
- `REQ-003`: `tests/agent/workflow/test_workflow_models.py` asserts the new exception type with the same construction (`stages=[]`).
- `REQ-004`: `uv run bandit -q -r scripts/agent -c pyproject.toml` reports no new finding.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow/models.py` | Modify: explicit `ValueError` raise replaces the assert; delete the `nosec B101` waiver | The assert disappears under `python -O` and violates the explicit-exceptions rule | REQ-001; REQ-002 | `scripts/agent/workflow/models.py` line 132 (`assert self.stages, "WorkflowDef requires at least one stage"  # nosec B101 — ...`) inside `def __post_init__` (checked in Step 2) | `tests/agent/workflow/test_workflow_models.py` | Verified |
| `tests/agent/workflow/test_workflow_models.py` | Modify: `pytest.raises(ValueError)` replaces the `AssertionError` pin; rename `test_empty_stages_raises_assertion` to match | The pin asserts the removed exception type | REQ-003 | `tests/agent/workflow/test_workflow_models.py` line 130 (`with pytest.raises(AssertionError):`, method `test_empty_stages_raises_assertion`, checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/models.py` | sibling `__post_init__` `ValueError` precedent justifying the chosen type | REQ-001 |
| `scripts/agent/workflow/workflow_loader.py` | confirms the loader validates non-empty stages first (line 129-130) and imports `models` (line 21), which rules out a typed-import variant (see Design D1) | REQ-002 |
| `scripts/agent/workflow/validate.py` | only catches `WorkflowLoadError` (line 44); shows no production catch site changes | REQ-002 |
| `skills/DESIGN.md` | the explicit-exceptions rule being enforced (line 219) | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg "nosec\|assert" scripts/agent/workflow/models.py` returns nothing.
- `AC-2` (REQ-003): the model test passes asserting `ValueError` for `stages=[]`.
- `AC-3` (REQ-004): the bandit command reports no new finding.

## Tests
- Updated pin in `tests/agent/workflow/test_workflow_models.py` (REQ-003).
- Targeted run per the Issue (no full-suite run): `uv run pytest tests/agent/workflow/test_workflow_models.py tests/agent/workflow/test_workflow_loader.py -q` (loader module included as the only production construction consumer).

## Documentation Impact
N/A (verified): no doc text describes the assert or its exception type; the workflow-models docs describe the invariant itself, which is unchanged (Issue Documentation Impact: None expected).

## Assumptions
- The Issue's phrase "the only remaining `nosec` waiver in the workflow package" is imprecise: `scripts/agent/workflow/tool_call_state_ops.py` line 138 carries a `nosec B608` (SQL-concatenation) waiver. The claim holds for `nosec B101` assert waivers only; the B608 waiver is out of scope and untouched.
- The Issue's `Needs confirmation` question (plain `ValueError` vs workflow-typed error) is resolved toward `ValueError` (recommended, see Design D1); proceed unless the owner objects.

- Adversarial check (Step 3a, this pass): nothing catches `AssertionError` on the workflow path (`rg` over `scripts/agent/workflow` and the tests finds only the pin at `tests/agent/workflow/test_workflow_models.py:130` and an unrelated mock side effect at `test_workflow_engine.py:1152`); the only `except ValueError` sites in the package are in `state_store.py:512,524`, which do not wrap `WorkflowDef` construction; every other `WorkflowDef(` construction (loader `:207` and 16 test sites) passes non-empty `stages`, so the raise is reachable only from the pin.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: the Issue's Unresolved Question was resolved with repository evidence (see Design D1) | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow/models.py` | Modify | Low | N/A (Path A) | N/A (Path A) | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_models.py` | Modify | Low | N/A (Path A) | N/A (Path A) | not applicable (rsynced) |

## Design
Consumer check (Path A direct verification, `rg` for `WorkflowDef(`): the only production construction site is `scripts/agent/workflow/workflow_loader.py` line 207, outside any `try` that catches `ValueError`/`AssertionError`; `scripts/agent/workflow/validate.py` catches only `WorkflowLoadError` (line 44), so raising `ValueError` from a direct construction propagates exactly where `AssertionError` propagates today — no catch-site behavior change (the `except ValueError` sites in `scripts/agent/workflow/state_store.py` lines 488/500 parse timestamps and never wrap `WorkflowDef` construction; `not affected`). Remaining constructors are test fixtures with non-empty stages (`tests/agent/test_orchestrator.py`, `tests/agent/workflow/test_workflow_models.py`; `not affected` beyond the target test row). Predictable fallout check: module sizes unchanged by a one-line swap; no covered instruction file gains text; no pinned counts, tool inventory, or generated blocks. Validation quality baseline (Step 5): tree clean against `master`, so `diff-cover` measures no changed lines before implementation; suite baseline recorded 2026-12-21 at `8f5dad4e0`: 20308 passed, 1 skipped (filtered run per `rules/toolchain.md` section 7); the 90% diff-coverage threshold applies to this Plan's changed `scripts/` line.

Decision D1 (exception type): `ValueError` (recommended) over a workflow-typed variant. Ground: `WorkflowLoadError` is defined in `scripts/agent/workflow/workflow_loader.py` line 66, and the loader imports `agent.workflow.models` (line 21) — importing it into `models.py` would create a circular import; relocating the class to a shared errors module exceeds the Issue's "single-site change" instruction. The closest sibling precedent for a `__post_init__` invariant is `scripts/agent/memory/models.py` raising `ValueError`. The Issue states either type satisfies it; proceed with `ValueError` per the recommended-option policy.

## Implementation steps
1. **Phase 1: Replace the assert**
   - [ ] Replace the assert with the `ValueError` raise and delete the `nosec` waiver in `scripts/agent/workflow/models.py` (`REQ-001`; `scripts/agent/workflow/models.py`).
2. **Phase 2: Update the test pin**
   - [ ] Change `pytest.raises(AssertionError)` to `pytest.raises(ValueError)` and rename the test method in `tests/agent/workflow/test_workflow_models.py` (`REQ-003`; `tests/agent/workflow/test_workflow_models.py`).
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run `uv run pytest tests/agent/workflow/test_workflow_models.py tests/agent/workflow/test_workflow_loader.py -q`, `uv run bandit -q -r scripts/agent -c pyproject.toml`, and `uv run python tools/run_validation_gates.py` (`REQ-004`; `scripts/agent/workflow/models.py`).
   - [ ] Hand-off to `skills/deploy/SKILL.md` (deploy is the user's decision, approval gate; prerequisite: the change is committed and pushed first; the running agent restarts at deploy) (`REQ-004`; `scripts/agent/workflow/models.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Static) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/workflow/models.py` | Static contract | `rg "nosec\|assert" scripts/agent/workflow/models.py` | No matches |
| `tests/agent/workflow/test_workflow_models.py` | Unit (updated pin) + loader characterization | `uv run pytest tests/agent/workflow/test_workflow_models.py tests/agent/workflow/test_workflow_loader.py -q` | New-type pin passes; loader tests unchanged |
| `scripts/agent/workflow/models.py` | Security static | `uv run bandit -q -r scripts/agent -c pyproject.toml` | No new finding |
| Whole Plan | Fast gates | `uv run python tools/run_validation_gates.py` | All mapped gates Pass |

## Risks
- **Risk**: a hidden consumer catches `AssertionError` around `WorkflowDef` construction and would stop firing → **Mitigation**: Step 3 `rg` enumeration found no production or test catch site for `AssertionError` around construction (only `WorkflowLoadError` at `validate.py:44` and unrelated `ValueError` timestamp sites); the targeted loader test run confirms.
- **Risk**: `ValueError` could be swallowed by a future generic `except ValueError` in callers added later → **Mitigation**: the message text stays identical for diagnostics per the Issue constraint; noted in the docstring of `__post_init__`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Replace the assert (`scripts/agent/workflow/models.py`) | Completed | — | 20261222-215808 |  |
| 2 | Phase 2: Update the test pin (`tests/agent/workflow/test_workflow_models.py`) | Completed | — | 20261222-215808 |  |
| 3 | Phase 3: Verification and deployment hand-off | Completed | — | 20261222-215808 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-174649_1_scripts_agent_workflow_models.py.md | 1,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-020100_flowrev004_model-invariant-assert.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-223100
- **Evidence revision**: e0364488b8d63ccc706b2a30aa35f0f5034f724b
- **Related target files**: `scripts/agent/workflow/models.py`, `tests/agent/workflow/test_workflow_models.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Summary and Required Changes; assert site verified at `models.py:132` | `scripts/agent/workflow/models.py` | 1 | AC-1 | `rg` row in Validation plan | Explicit in issue |
| REQ-002 | Issue Constraints (no behavior change for valid definitions); loader pre-validation verified at `workflow_loader.py:129-130` | `scripts/agent/workflow/models.py` | 1 | AC-2 | `tests/agent/workflow/test_workflow_loader.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes (test expectation updated); pin verified at `test_workflow_models.py:130` | `tests/agent/workflow/test_workflow_models.py` | 2 | AC-2 | `uv run pytest tests/agent/workflow/test_workflow_models.py -q` | Explicit in issue |
| REQ-004 | Issue Acceptance Criteria (bandit command) | `scripts/agent/workflow/models.py` | 3 | AC-3 | `uv run bandit -q -r scripts/agent -c pyproject.toml` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-174649 -->
