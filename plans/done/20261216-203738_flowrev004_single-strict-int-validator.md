## Goal
- Give the "real int, not a bool" rule one predicate, `is_strict_int()`, placed next to `strict_int()` in `scripts/shared/config_field_types.py`, and make `_require_int()` in `scripts/agent/workflow/workflow_loader.py` and `_validate_lease_duration()` (in `scripts/agent/workflow/attempt_ops.py` once the flowrev002 move has landed) call it while keeping their own exception types and messages unchanged.

## Priority
Low

## Scope
- **In-Scope**: adding `is_strict_int(value) -> TypeGuard[int]` to `scripts/shared/config_field_types.py` and rewriting `strict_int()` to call it; replacing the `type(value) is not int` test in `_require_int()` and the `isinstance(...) or isinstance(..., bool)` test in `_validate_lease_duration()` with the predicate; removing the duplicated bool-subclass prose from `_validate_lease_duration()`'s docstring; unit tests for the predicate; tests that pin the exception type and message for a bool at both call sites.
- **Out-of-Scope**: the status-vocabulary guard dedup (flowrev003); the loader's dead `.get()` fallbacks and double `retry_on` validation (flowrev014); the lease duration formula and `_LEASE_MARGIN_SEC`; the other bool-excluding int checks in `scripts/shared/mcp_health_contract.py` and `scripts/agent/services/config_validators.py`; unifying the two exception types; the minimum-value rules, which stay per call site.
- **Dependencies**: Two ordering dependencies, both recorded below as `Depends on` bullets. The flowrev002 Plan moves `_validate_lease_duration()` into `attempt_ops.py` and deletes `idempotency_ops.py`, so this change edits the surviving file. The flowrev014 Plan cleans up `workflow_loader.py`, so `_require_int()` is edited against the cleaned file. No other Issue or Plan is named by the source Issue.
  - **Depends on**: plans/20261216-202745_flowrev002_merge-attempt-lease-ops.md | phase all | `_validate_lease_duration()` moves from `idempotency_ops.py` into `attempt_ops.py`; the lease-side row of this Plan targets the surviving file
  - **Depends on**: plans/20261216-203448_flowrev014_validate-workflow-definition-once.md | phase all | the loader cleanup edits `_validate()` and `load()` in `workflow_loader.py`; `_require_int()` is changed after it so the two edits do not collide

## Background
- Verified at HEAD `db23b905`: `_require_int(value, label, minimum)` in `scripts/agent/workflow/workflow_loader.py` (lines 86-99) raises `WorkflowLoadError(f"{label} must be an integer, got {type(value).__name__}: {value!r}")` when `type(value) is not int`, then `WorkflowLoadError(f"{label} must be >= {minimum}")` below the minimum. Its docstring explains why `type(value) is not int` rejects `bool`.
- `_validate_lease_duration(lease_duration_sec)` in `scripts/agent/workflow/idempotency_ops.py` (lines 13-27) raises `TypeError(f"lease_duration_sec must be an int, got {type(lease_duration_sec).__name__}")` when `not isinstance(x, int) or isinstance(x, bool)`, then `ValueError(f"lease_duration_sec must be positive, got {lease_duration_sec!r}")` when `<= 0`. Its docstring restates the bool-subclass reason. This is the only `isinstance(..., bool)` / "subclass of int" site under `scripts/agent/workflow` today (`rg` result, checked in Step 3).
- A third spelling already exists in the leaf layer: `strict_int(value, field_path)` in `scripts/shared/config_field_types.py` (lines 103-110) uses `isinstance(value, bool) or not isinstance(value, int)` and raises `ConfigFieldTypeError`. `agent/services/typed_validators.py` and `agent/services/config_validators.py` already import from this module, so the `agent -> shared` direction is established; `.importlinter` `shared-is-leaf` forbids only the reverse.
- The same number is validated twice on one path: the loader checks `stages[i].timeout_sec` (minimum 1), then `WorkflowEngine.run_stage` adds `_LEASE_MARGIN_SEC` and `StateStore.begin_stage_if_new()` calls `_validate_lease_duration()` before any DB mutation.
- The two call sites raise different types for the same defect: a bool stage timeout raises `WorkflowLoadError` (caught by `services/workflow_schema.py` and `startup_component_init.py`); a bool lease duration raises `TypeError` (not caught by the engine's retry loop).
- Corrected understanding versus the Issue's own wording: bool tests already exist on both sides. `tests/agent/workflow/test_workflow_loader.py` parametrizes `True` for `timeout_sec` (`test_non_int_timeout_sec_rejected`, line 241) and for `max_attempts`/`retry_wait_sec` (`test_non_int_policy_number_rejected`, line 260); `tests/agent/workflow/test_workflow_state_store.py` parametrizes `True` and `False` for `lease_duration_sec` (`test_begin_stage_if_new_rejects_invalid_lease`, line 211). They assert only a field-name `match=` on the loader side and `pytest.raises((TypeError, ValueError))` on the lease side, so neither pins the exception type or message that the Issue says must not change.
- Precedent: the loader-side validator came from `wfreview003` and `wfaudit004`; the lease-side copy was written later and re-derived the rule.

## Problem
- The bool-subclass trap is encoded in two private validators with two spellings of the test and two explanatory docstrings, next to a third spelling in `shared.config_field_types.strict_int`. A new numeric setting will be written a fourth way unless the rule has one predicate to call.

## Reason for Change
- The coercion bug was already fixed once in the loader. The lease-side copy is on the hot path of every stage start. One predicate prevents the bug from reappearing in the next numeric parameter, and it is a small, behavior-preserving change.

## Implementation Intent
- Add `is_strict_int()` beside `strict_int()` and make `strict_int()` use it, so the bool exclusion lives in one function in the repository's leaf layer. Each workflow validator keeps its own exception type, message and minimum rule and replaces only its boolean test with a call to the predicate. Pin the unchanged types and messages with tests before and after the refactor.

## Requirements
- `REQ-001`: `scripts/shared/config_field_types.py` defines `is_strict_int(value: object) -> TypeGuard[int]` that returns True only for an `int` that is not a `bool`; `strict_int()` calls it and keeps its `ConfigFieldTypeError` behavior and message unchanged.
- `REQ-002`: `_require_int()` in `scripts/agent/workflow/workflow_loader.py` uses `is_strict_int()` for its type test, raising the same `WorkflowLoadError` type with the same message for a non-int or bool value and the same `>= minimum` error.
- `REQ-003`: `_validate_lease_duration()` in `scripts/agent/workflow/attempt_ops.py` uses `is_strict_int()` for its type test, raising the same `TypeError` message for a non-int or bool value and the same `ValueError` for a non-positive value, still before any DB mutation; its docstring drops the duplicated bool-subclass explanation and points to `is_strict_int()`.
- `REQ-004`: tests cover the predicate directly and pin the exception type and message that a bool produces at each call site: `tests/shared/test_config_field_types.py` gains a predicate test class, `tests/agent/workflow/test_workflow_loader.py` gains a test that `True` as `stages[i].timeout_sec` raises `WorkflowLoadError` with the unchanged text, and `tests/agent/workflow/test_workflow_state_store.py` gains a test that `True` as `lease_duration_sec` raises `TypeError` with the unchanged text.
- `REQ-005`: the bool-exclusion test exists in one function: `rg "subclass of int|isinstance\(.*bool" scripts/agent/workflow` returns no match, and bypassing the predicate makes the bool tests fail.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/config_field_types.py` | Add `is_strict_int()` immediately before `strict_int()` and rewrite `strict_int()` to call it; add `TypeGuard` to the `typing` import | The predicate must live next to the existing shared strict-int owner so there is one bool-exclusion function | REQ-001, REQ-005 / AC-1, AC-4 | `strict_int()` at lines 103-110 holds `isinstance(value, bool) or not isinstance(value, int)`; the module imports `Any, NoReturn` from `typing` (line 22); `_reject_type` is `NoReturn`; 11585 B against the 32768 B gate; radon cc grade A for every function (checked in Step 3) | `tests/shared/test_config_field_types.py` | Verified |
| `scripts/agent/workflow/workflow_loader.py` | Import `is_strict_int` from `shared.config_field_types`; replace `type(value) is not int` in `_require_int()` with `not is_strict_int(value)`; keep both messages; rewrite the docstring to reference the predicate | The loader owns the first of the two duplicate spellings | REQ-002, REQ-005 / AC-2, AC-4 | `_require_int` at lines 86-99 (`type(value) is not int` at line 93) called at lines 142, 154 and 155; imports already include `shared.runtime_paths`; 7727 B; `_require_int` cc grade A (3) (checked in Step 3) | `tests/agent/workflow/test_workflow_loader.py` | Verified |
| `scripts/agent/workflow/attempt_ops.py` | After the flowrev002 move lands, import `is_strict_int` and replace the `isinstance` pair in `_validate_lease_duration()` with `not is_strict_int(...)`; keep the `TypeError` and `ValueError` messages; shorten the docstring | The lease validator is the second duplicate spelling; flowrev002 moves it into this file, so this file is the surviving owner | REQ-003, REQ-005 / AC-3, AC-4 | Today the function is at `scripts/agent/workflow/idempotency_ops.py:13-27` (the only `isinstance(..., bool)` under `scripts/agent/workflow`); the flowrev002 Plan moves it verbatim into `attempt_ops.py`, which exists (2081 B) and already imports `shared.json_utils` (checked in Step 3) | `tests/agent/workflow/test_workflow_state_store.py` | Verified |
| `tests/shared/test_config_field_types.py` | Import `is_strict_int`; add a `TestIsStrictInt` class: True for `0`, `1`, `-1`; False for `True`, `False`, `1.5`, `"1"`, `None`, `[1]` | The new shared predicate needs a direct test, including the bool case | REQ-004 / AC-5 | `TestStrictInt` at lines 98-117 is the neighbor pattern and the import block starts at line 13; 19244 B (checked in Step 3) | itself | Verified |
| `tests/agent/workflow/test_workflow_loader.py` | Add one test in `TestWorkflowLoaderNumericValidation` asserting that `True` as `stages[1].timeout_sec` raises `WorkflowLoadError` whose text is `stages[1].timeout_sec must be an integer, got bool: True` | The existing `True` case matches only the field name, so it does not pin the unchanged message | REQ-004, REQ-002 / AC-2, AC-5 | `test_non_int_timeout_sec_rejected` at line 241 asserts `match="timeout_sec"` only; `_VALID` fixture and `_write_json` helper are in the same file (checked in Step 3) | itself | Verified |
| `tests/agent/workflow/test_workflow_state_store.py` | Add one test asserting that `True` as `lease_duration_sec` raises `TypeError` with the text `lease_duration_sec must be an int, got bool` and writes no `attempts` row | The existing parametrized case accepts `TypeError` or `ValueError`, so it does not pin the unchanged type | REQ-004, REQ-003 / AC-3, AC-5 | `test_begin_stage_if_new_rejects_invalid_lease` at line 211 uses `pytest.raises((TypeError, ValueError))`; the `store` fixture and `create_task` are in the same file; the flowrev002 Plan edits only this file's imports and one patch string (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/workflow/idempotency_ops.py` | Holds `_validate_lease_duration()` and `begin_stage_if_new()` until the flowrev002 plan lands; the source of the verbatim move | REQ-003 |
| `scripts/agent/workflow/state_store.py` | `StateStore.begin_stage_if_new()` is the production caller of the lease validator; no edit | REQ-003 |
| `scripts/agent/workflow/workflow_engine.py` | Computes `lease_duration_sec = timeout_sec + _LEASE_MARGIN_SEC`; the formula stays | REQ-003 |
| `scripts/agent/services/workflow_schema.py` | Catches `WorkflowLoadError` for the startup preflight; verification of the unchanged loader error type | REQ-002 |
| `scripts/agent/startup_component_init.py` | Startup caller that surfaces the loader error; verification only | REQ-002 |
| `.importlinter` | `shared-is-leaf` contract: the predicate lives in `shared/` and imports nothing from `agent` | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): `is_strict_int(True)` and `is_strict_int(False)` return False, `is_strict_int(0)`, `is_strict_int(1)` and `is_strict_int(-1)` return True, and `strict_int()` still raises `ConfigFieldTypeError` with its current text for a bool.
- `AC-2` (REQ-002): `True` as a stage timeout still raises `WorkflowLoadError` with the text `stages[1].timeout_sec must be an integer, got bool: True`; a value below the minimum still raises `... must be >= {minimum}`.
- `AC-3` (REQ-003): `True` as `lease_duration_sec` still raises `TypeError` (`lease_duration_sec must be an int, got bool`) and `0` or a negative int still raises `ValueError`, before any `attempts` row is written.
- `AC-4` (REQ-005): `rg "subclass of int|isinstance\(.*bool" scripts/agent/workflow` returns no match, and `PYTHONPATH=scripts uv run lint-imports` reports 10 contracts kept.
- `AC-5` (REQ-004, REQ-005): the new loader and lease tests and the existing `True` cases fail when `is_strict_int()` is made to accept a bool, and pass again after the revert.

## Tests
- `REQ-001`: `TestIsStrictInt` in `tests/shared/test_config_field_types.py`; the existing `TestStrictInt` stays unmodified and must keep passing.
- `REQ-002`: the new message-pinning test in `tests/agent/workflow/test_workflow_loader.py`, plus the existing numeric-validation tests unmodified.
- `REQ-003`: the new type-and-message test in `tests/agent/workflow/test_workflow_state_store.py`, plus the existing `test_begin_stage_if_new_rejects_invalid_lease` unmodified.
- `REQ-004`, `REQ-005`: the mutation check in the Validation plan.
- Add the new tests first and run them against the unrefactored code to confirm they pass (behavior lock), then refactor.

## Documentation Impact
- N/A: no `docs/*.md` change. No narrative doc quotes either validator's message, and `config_field_types.py` is not in a generated reference domain (`tools/generate_reference_table.py` has no `shared` type; `rg strict_int registry` found no entry and no narrative doc names `is_strict_int` or quotes either validator message). `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` is unchanged (REQ-002, REQ-003).

## Assumptions
- Placement (falsifiable): the predicate goes in `scripts/shared/config_field_types.py` next to `strict_int()`, not in a new `agent.workflow` module and not in `shared/json_utils.py`. Reasons: the Issue's 2026-12-16 correction resolves placement to this module, `strict_int()` already is the owner of this rule and `agent` already imports from the module, and an `agent.workflow`-local predicate would add a fourth spelling beside `strict_int()`. Falsified if `PYTHONPATH=scripts uv run lint-imports` reports fewer than 10 kept contracts or a circular import appears.
- Reusing `strict_int()` itself at the two call sites is rejected: it raises `ConfigFieldTypeError` and omits the value from its text, so each call site would have to catch and re-raise to keep its own type and message, using an exception as a predicate.
- Return type (falsifiable): the predicate is annotated `TypeGuard[int]` rather than the Issue's example `-> bool`, because `strict_int()` and `_require_int()` return the narrowed value and the previous `isinstance` test narrowed it for mypy. A `TypeGuard` result is still a `bool` at runtime. Falsified if `uv run mypy scripts/shared scripts/agent/workflow` rejects it; the fallback is `-> bool` with an `int` annotation at the call site.
- Behavior difference (falsifiable, accepted): `_require_int()` rejects any `int` subclass through `type(value) is not int`, while the predicate rejects only `bool`. The loader input is `orjson` output, which yields `int` or `bool` only, so no accepted input changes; a non-bool `int` subclass such as an `IntEnum` would now pass the type test. Falsified if a test or caller feeds an `int` subclass other than `bool` to `_require_int()`.
- The open question on a bool lease duration raising `TypeError` or the loader's error family has no owner decision in the Issue; the Issue's default (keep both types and messages, extract only the predicate) is adopted. The loader error is a config-shape failure at startup and the lease error is a runtime argument failure, so the classes stay distinct. Falsified if the owner decides a bool lease duration should raise the loader's error.
- The Issue's request to add one bool test per call site is already met by the existing `True` cases at `test_workflow_loader.py` line 241 and `test_workflow_state_store.py` line 211; the new tests add the missing pins on the unchanged type and text instead of duplicating those cases.
- The lease-side row targets `attempt_ops.py` on the assumption that the flowrev002 Plan lands first, as its `Depends on` bullet requires. Falsified if flowrev002 is dropped; the row would then target `idempotency_ops.py` and the Plan needs an amendment.
- Post-freeze overlap findings (Step 8b), judged against the other Plans' designs: (1) `scripts/agent/workflow/attempt_ops.py`, also targeted by the flowrev005, flowrev002 and flowrev003 Plans: compatible with flowrev005 (it edits only the return expression of `lease_expires_from()`) and flowrev003 (it edits only the status guard in `finish_attempt()`), and a sequencing dependency on flowrev002 (recorded as a `Depends on` bullet); this Plan edits only `_validate_lease_duration()`, so the edits touch different functions. (2) `scripts/agent/workflow/workflow_loader.py`, also targeted by the flowrev014 Plan: a sequencing dependency, already recorded as a `Depends on` bullet; flowrev014 edits `_validate()` and `load()` while this Plan edits `_require_int()`. (3) `tests/agent/workflow/test_workflow_state_store.py`, also targeted by the flowrev001 and flowrev002 Plans: compatible; flowrev001 rewrites the artifact tests and flowrev002 changes the imports and one patch string, while this Plan only adds a new test that calls `begin_stage_if_new()` under whichever import survives.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner wants a bool lease duration to raise the loader's error family instead of `TypeError` | No document states the policy on config-shape errors versus runtime argument errors | Owner decision; the Issue default (keep `TypeError`) is adopted and recorded in Assumptions, and changing it later is a one-line follow-up | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/config_field_types.py` | Modify | Medium: `strict_int()` is imported by `agent/services/typed_validators.py`, `agent/services/config_validators.py`, `shared/mcp_config.py`, `shared/tool_transport_invoker.py` and `mcp_servers/shell/shell_models.py`; its behavior and message do not change | 5 | N/A | not applicable (rsynced) |
| `scripts/agent/workflow/workflow_loader.py` | Modify | Low: private `_require_int()` called three times in the file; no signature change | 1 | N/A | not applicable (rsynced) |
| `scripts/agent/workflow/attempt_ops.py` | Modify | Low: private `_validate_lease_duration()` called only by `begin_stage_if_new()`; no signature change | 0 | N/A | not applicable (rsynced) |
| `tests/shared/test_config_field_types.py` | Modify | Low: test-only addition | 5 | N/A | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_loader.py` | Modify | Low: test-only addition | 1 | N/A | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_state_store.py` | Modify | Low: test-only addition | 7 | N/A | not applicable (rsynced) |

## Design
- Path B because the Plan has 6 target rows, more than the Path A limit of 3; the change itself adds no public runtime interface beyond one pure helper.
- Architecture check: `PYTHONPATH=scripts uv run lint-imports` reports 10 kept, 0 broken at HEAD. `shared` imports no `agent` module, and `agent.workflow` already imports `shared.json_utils` and `shared.runtime_paths`, so `agent.workflow -> shared.config_field_types` adds no new layer edge.
- Considered and rejected: a predicate in `shared/json_utils.py` (the first draft; adds a fourth spelling next to `strict_int()`), a predicate local to `agent.workflow` (leaves `strict_int()` as a second spelling), and calling `strict_int()` from both call sites (changes error types or needs catch-and-rewrap).
- Predicate body: `return isinstance(value, int) and not isinstance(value, bool)`. `strict_int()` becomes `if not is_strict_int(value): _reject_type(field_path, RULE_INT, value)` then `return value`.
- Call-site shape: `_require_int()` becomes `if not is_strict_int(value): raise WorkflowLoadError(<same f-string>)`. `_validate_lease_duration()` becomes `if not is_strict_int(lease_duration_sec): raise TypeError(<same f-string>)`; the `<= 0` branch is untouched. Its docstring keeps "Rejects None, bool, 0, negatives, floats, and strings" and replaces the bool-subclass sentence with a reference to `shared.config_field_types.is_strict_int`.
- Consumer scan: the change adds a function and rewrites `strict_int()`'s body without changing its signature or messages. `strict_int()`'s importers (listed in Affected areas) are not affected: `not affected: signature, return value and error text are unchanged`.
- Predictable fallout check: module size gate: `config_field_types.py` 11585 B, `workflow_loader.py` 7727 B, `attempt_ops.py` 2081 B, all far below 32768 B; no skill, pinned-count, tool-inventory or generated-block item applies (`not affected: no instruction file, list, tool or generated reference changes`).
- Validation quality baseline at HEAD: `radon cc` grades A for `_require_int` (3), `_validate_lease_duration` (4), and every `config_field_types.py` function; `vulture --min-confidence 80` and `bandit -c pyproject.toml` report no finding on the three source files (exit 0, files scanned). The `diff-cover` threshold in `rules/toolchain.md` section 7 is 90% of changed lines; the new tests cover every changed `scripts/` line, so the Plan keeps that threshold.

## Implementation steps
1. **Phase 1: Behavior lock and shared predicate**
   - [ ] Add the predicate test class to `tests/shared/test_config_field_types.py` and the two message-pinning tests to `tests/agent/workflow/test_workflow_loader.py` and `tests/agent/workflow/test_workflow_state_store.py`; run them against the unrefactored code and confirm the two workflow tests pass (REQ-004; rows 4, 5 and 6 of Implementation Target Files).
   - [ ] Add `is_strict_int()` to `scripts/shared/config_field_types.py` and rewrite `strict_int()` to call it (REQ-001; row 1).
2. **Phase 2: Call sites**
   - [ ] Replace the type test in `_require_int()` in `scripts/agent/workflow/workflow_loader.py` (REQ-002; row 2).
   - [ ] Replace the type test and shorten the docstring in `_validate_lease_duration()` in `scripts/agent/workflow/attempt_ops.py` (REQ-003; row 3).
3. **Phase 3: Verification and deployment**
   - [ ] Run the tests, static checks and mutation check of the Validation plan against `scripts/shared/config_field_types.py`, `scripts/agent/workflow/workflow_loader.py` and `scripts/agent/workflow/attempt_ops.py` (REQ-005).
   - [ ] Deploy hand-off: after the change is committed and pushed, hand the `scripts/` change to `skills/deploy/SKILL.md`; deploying is the user's decision (approval gate) (REQ-005; rows 1-3).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/config_field_types.py` | Unit: predicate and existing `strict_int` tests | `uv run pytest tests/shared/test_config_field_types.py` | All pass (REQ-001) |
| `scripts/agent/workflow/workflow_loader.py` | Unit: loader tests with the new message pin | `uv run pytest tests/agent/workflow/test_workflow_loader.py tests/agent/workflow/test_workflow_state_store.py` | All pass (REQ-002, REQ-003) |
| `scripts/agent/workflow/attempt_ops.py` | Unit and integration: workflow package, then shared | `uv run pytest tests/agent/workflow` then `uv run pytest tests/shared` | All pass |
| `scripts/agent/workflow/workflow_loader.py` | Static check for AC-4 | `rg -e "subclass of int" -e "isinstance\(.*bool" scripts/agent/workflow` | No match |
| `scripts/shared/config_field_types.py` | Type, lint and architecture | `uv run mypy scripts/agent/workflow scripts/shared`; `uv run ruff check scripts/agent/workflow scripts/shared`; `PYTHONPATH=scripts uv run lint-imports` | No error, no new suppression, 10 contracts kept |
| `scripts/agent/workflow/attempt_ops.py` | Mutation check (REQ-005, AC-5) | Temporarily change `is_strict_int()` to accept a bool, run the loader and state-store tests, then revert | The new pins and the existing `True` cases fail; after the revert they pass |
| `scripts/shared/config_field_types.py` | Coverage and gates | `uv run python tools/run_validation_gates.py` | Gates pass; diff-cover meets the `rules/toolchain.md` section 7 threshold |

## Risks
- **Risk**: `is_strict_int()` accepts an `int` subclass other than `bool` that `_require_int()` rejected before → **Mitigation**: the loader input is `orjson` output (`int` or `bool` only); the behavior difference is recorded in Assumptions and no caller passes another subclass (checked in Step 3).
- **Risk**: the flowrev002 move has not landed when this Plan is implemented, so the lease validator is still in `idempotency_ops.py` → **Mitigation**: the `Depends on` bullet gates the procedure; if it is violated, stop and amend the row rather than editing the old file.
- **Risk**: the flowrev014 cleanup shifts the line numbers cited here → **Mitigation**: every edit is located by symbol (`_require_int`, `_validate_lease_duration`, `strict_int`), not by line number.
- **Risk**: `strict_int()` has many importers, so a body change could alter a shared message → **Mitigation**: its signature and `_reject_type` call are unchanged, and the existing `TestStrictInt` cases pin the text.
- **Risk**: `TypeGuard[int]` fails mypy at a call site that already declares the argument as `int` → **Mitigation**: fall back to `-> bool` with a local annotation; recorded as falsifiable in Assumptions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the behavior-lock tests in `tests/shared/test_config_field_types.py`, `tests/agent/workflow/test_workflow_loader.py` and `tests/agent/workflow/test_workflow_state_store.py`, then add `is_strict_int()` to `scripts/shared/config_field_types.py` and route `strict_int()` through it | Completed | — | 20261218-143425 |  |
| 2 | Route `_require_int()` in `scripts/agent/workflow/workflow_loader.py` and `_validate_lease_duration()` in `scripts/agent/workflow/attempt_ops.py` through `is_strict_int()` | Completed | — | 20261218-143425 |  |
| 3 | Run the tests, static checks and mutation check, and hand off the deploy to `skills/deploy/SKILL.md` for the three `scripts/` files | In Progress | 20261218-143451 | — | Tests, static checks and the mutation check are done; deploy hand-off awaits owner confirmation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-192248_01_scripts_shared_config_field_types.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261217-192248_02_scripts_agent_workflow_workflow_loader.py.md | 2,3 | Procedure | Completed | — | — |
| implementations/20261217-192248_03_scripts_agent_workflow_attempt_ops.py.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-135104_flowrev004_single-strict-int-validator.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-203738
- **Evidence revision**: db23b905449831377cebaae5b075e1ec3c0f16d2
- **Related target files**: `scripts/shared/config_field_types.py`, `scripts/agent/workflow/workflow_loader.py`, `scripts/agent/workflow/attempt_ops.py`, `tests/shared/test_config_field_types.py`, `tests/agent/workflow/test_workflow_loader.py`, `tests/agent/workflow/test_workflow_state_store.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (extract one function) and Background (shared `strict_int` at `config_field_types.py:103-110`) | `scripts/shared/config_field_types.py` | 1 | AC-1 | `TestIsStrictInt` and `TestStrictInt` in `tests/shared/test_config_field_types.py` | Confirmed by repository evidence |
| REQ-002 | Issue Background (`_require_int` in `workflow_loader.py`) and Constraints (`WorkflowLoadError` stays) | `scripts/agent/workflow/workflow_loader.py` | 2 | AC-2 | Message-pinning loader test in `tests/agent/workflow/test_workflow_loader.py` | Confirmed by repository evidence |
| REQ-003 | Issue Background (`_validate_lease_duration`) and Constraints (raise before DB mutation); Dependencies (flowrev002 move) | `scripts/agent/workflow/attempt_ops.py` | 2 | AC-3 | Type-and-message lease test in `tests/agent/workflow/test_workflow_state_store.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (bool tests per call site); corrected: bool cases already exist, pins are missing | `tests/shared/test_config_field_types.py` | 1 | AC-1, AC-5 | `TestIsStrictInt` in itself | Derived from confirmed evidence |
| REQ-004 | Issue Required Changes (bool tests per call site); corrected: bool cases already exist, pins are missing | `tests/agent/workflow/test_workflow_loader.py` | 1 | AC-2, AC-5 | New loader pin test in itself | Derived from confirmed evidence |
| REQ-004 | Issue Required Changes (bool tests per call site); corrected: bool cases already exist, pins are missing | `tests/agent/workflow/test_workflow_state_store.py` | 1 | AC-3, AC-5 | New lease pin test in itself | Derived from confirmed evidence |
| REQ-005 | Issue Acceptance Criteria (one bool-exclusion function; tests fail when the helper is bypassed) | `scripts/shared/config_field_types.py` | 3 | AC-4, AC-5 | Mutation check and `lint-imports` in the Validation plan | Explicit in issue |
| REQ-005 | Issue Acceptance Criteria (one bool-exclusion function; tests fail when the helper is bypassed) | `scripts/agent/workflow/workflow_loader.py` | 3 | AC-4, AC-5 | `rg` check and mutation check in the Validation plan | Explicit in issue |
| REQ-005 | Issue Acceptance Criteria (one bool-exclusion function; tests fail when the helper is bypassed) | `scripts/agent/workflow/attempt_ops.py` | 3 | AC-4, AC-5 | `rg` check and mutation check in the Validation plan | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-192248 -->
