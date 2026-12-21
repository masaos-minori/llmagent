## Goal
- Remove the two production `assert` statements in the command handlers by giving `parse_int_arg` a return type that is `int` whenever a default is supplied, so no call site has to narrow the value.

## Priority
Low

## Scope
- **In-Scope**: Two `@overload` signatures for `parse_int_arg` in `scripts/agent/commands/utils.py`; deleting `assert n is not None` in `_cmd_history` and `assert limit is not None` in `_session_list`.
- **Out-of-Scope**: A repo-wide assert inventory; the CI bandit severity floor (`-ll`); `parse_int_arg` runtime behavior; the other `parse_int_arg` callers (they pass no default and keep `int | None`).
- **Dependencies**: The sibling issue flowrev004 holds the same posture on the workflow side and is independent. The cmdrev001 Plan edits other regions of `cmd_session.py` (the `purge` dispatch and `db_session_ops.py`), not `_session_list`.

## Background
- `rg -n "^\s+assert " scripts/agent/commands/*.py` returns exactly two lines: `scripts/agent/commands/cmd_context.py:191` (`assert n is not None`) and `scripts/agent/commands/cmd_session.py:114` (`assert limit is not None`); bandit (`uv run bandit -q -r scripts/agent/commands -c pyproject.toml`) reports exactly those two as B101.
- Both call `parse_int_arg` with a non-`None` `default` (`default=5` in `_cmd_history`, `default=20` in `_session_list`), so the value cannot be `None`; the assert exists only for narrowing against the declared `int | None` return.
- `skills/DESIGN.md` line 219 requires explicit exceptions instead of `assert` in business logic.
- Four call sites exist: the two handlers above and `db_session_ops.py` lines 65 and 70, which pass no default.

## Problem
The package keeps production asserts the repository rule forbids, and the `parse_int_arg` signature pushes a narrowing obligation onto every call site that supplies a default.

## Reason for Change
Repository rule compliance, and removing a signature shape that manufactures assert call sites.

## Implementation Intent
Use the signature route: declare two overloads so a call with `default: int` returns `int` and a call without a default returns `int | None`. A scratch check in this cycle confirmed that mypy with the repository configuration accepts this form and narrows both call shapes without a new ignore; `scripts/shared/config_utils.py` (`get_non_negative_number`) already uses the same overload pattern. The explicit-`if` route is the fallback only if mypy on the real files rejects it.

## Requirements
- `REQ-001`: `parse_int_arg` has an `int`-returning overload for a call that passes an `int` default and an `int | None`-returning overload for a call without one; the implementation body and its runtime behavior are unchanged.
- `REQ-002`: `_cmd_history` and `_session_list` contain no `assert`, and `rg "^\s+assert " scripts/agent/commands/*.py` returns nothing.
- `REQ-003`: mypy stays clean on `scripts/` without a new `type: ignore`, and bandit reports no B101 for `scripts/agent/commands`.
- `REQ-004`: The user-visible validation output of `/history` and `/session list` is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/utils.py` | Modify `parse_int_arg` to add the two `@overload` signatures above the unchanged implementation. | The single `int \| None` return forces call sites that pass a default to narrow. | REQ-001, REQ-003; AC-1, AC-3 | `scripts/agent/commands/utils.py` `parse_int_arg` lines 54-82 (`default: int \| None = None`, returns `default` when `raw is None`); precedent `scripts/shared/config_utils.py` lines 98-120 (checked in Step 3) | `tests/agent/commands/test_command_arg_parsing.py` | Verified |
| `scripts/agent/commands/cmd_context.py` | Modify `_cmd_history` to delete `assert n is not None`. | The assert only narrows a value the new overload types as `int`. | REQ-002, REQ-004; AC-2, AC-4 | `scripts/agent/commands/cmd_context.py` lines 181-191 (`default=5`, `assert n is not None`) (checked in Step 2) | `tests/agent/commands/test_command_arg_parsing.py` | Verified |
| `scripts/agent/commands/cmd_session.py` | Modify `_session_list` to delete `assert limit is not None`. | The assert only narrows a value the new overload types as `int`. | REQ-002, REQ-004; AC-2, AC-4 | `scripts/agent/commands/cmd_session.py` lines 108-114 (`default=20`, `assert limit is not None`) (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/commands/db_session_ops.py` | The two other callers pass no default and keep `int \| None`. | REQ-001 |
| `scripts/shared/config_utils.py` | The existing overload pattern in this repository. | REQ-001 |
| `skills/DESIGN.md` | The Pythonic safety rule that forbids `assert` in business logic. | REQ-002 |
| `tests/agent/commands/test_agent_cmd_session.py` | The `/session list` tests. | REQ-004 |

## Acceptance Criteria
- AC-1 (REQ-001): `utils.py` shows the two overloads and the unchanged body, and the existing `test_parse_int_arg` cases (absent to default, absent without default to `None`) pass.
- AC-2 (REQ-002): `rg "^\s+assert " scripts/agent/commands/*.py` returns nothing.
- AC-3 (REQ-003): `uv run mypy` reports no new error and no new `type: ignore`; `uv run bandit -q -r scripts/agent/commands -c pyproject.toml` reports no B101.
- AC-4 (REQ-004): The existing `/history` and `/session list` tests stay green.

## Tests
- `REQ-001`: `uv run pytest tests/agent/commands/test_command_arg_parsing.py` (runtime behavior, including `test_parse_int_arg_returns_none_only_when_default_is_none`).
- `REQ-002`, `REQ-003`: `rg`, `uv run mypy`, and the bandit command; the overload is a typing change, so the type checker is its test and no new pytest case is added.
- `REQ-004`: `uv run pytest tests/agent/commands/test_agent_cmd_session.py`, and the `/history` tests found by `rg "_cmd_history" tests`.
- No full-suite run (the issue's Testing Expectations).

## Documentation Impact
N/A: no documentation describes `parse_int_arg`'s signature or these asserts (`rg parse_int_arg docs` is checked at implementation by the docs gates; the generated reference lists public signatures only and `utils.py` is a helper module).

## Assumptions
- Whether Low-tier B101 is tolerated is settled by the repository rule (`skills/DESIGN.md` line 219): the fix removes the asserts rather than tolerating them.
- The scratch mypy check used the repository configuration and a copy of the signature; the real files are re-checked at implementation.
- Compatible overlap: the cmdrev001 Plan edits `cmd_session.py` at the `purge` dispatch entry and a new validation coroutine, while this Plan edits `_session_list` (line 114); the regions differ.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether mypy accepts the overloads on the real `utils.py` and call sites exactly as in the scratch file. | The real files were not edited in this phase. | Run `uv run mypy` at implementation; fall back to the explicit `if value is None` form only if it rejects the overloads. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/utils.py` | Modify | Low: typing-only overloads | 1 | High (90% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_context.py` | Modify | Low: one statement | 8 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_session.py` | Modify | Low: one statement | 13 | High (95% single author) | not applicable (rsynced) |

## Design
- Path A (3 rows, no runtime interface change; the overloads are typing-only and the call signature at runtime is identical). Direct verification: `agent.commands.utils` has fan-in 3 and fan-out 1 (`agent.commands.exceptions`) with no cycle (`tools/scan_import_graph.py`); `parse_int_arg` has four production call sites and one test module (`rg` in Step 3); the two call sites that pass no default resolve to the `int | None` overload and keep their existing handling.
- Fallout: `utils.py` and the handlers are far below the 32768 B gate; `typing.overload` is imported from the standard library; no covered instruction file, pinned count, tool inventory, or generated block changes.
- Alternative rejected: replace each assert with an explicit `if value is None: ...; return`; it adds dead branches to two handlers and leaves the signature pushing the obligation to future callers.
- diff-cover baseline: not run; the tree is clean against `master`, so there are no changed lines; the 90% threshold of `rules/toolchain.md` section 7 applies at implementation, where the overload declarations are the only added lines.

## Implementation steps
1. **Phase 1: Typing change**
   - [ ] Add the two overloads to `parse_int_arg` (`REQ-001`, `REQ-003`; `scripts/agent/commands/utils.py`).
   - [ ] Delete the assert in `_cmd_history` (`REQ-002`, `REQ-004`; `scripts/agent/commands/cmd_context.py`).
   - [ ] Delete the assert in `_session_list` (`REQ-002`, `REQ-004`; `scripts/agent/commands/cmd_session.py`).
2. **Phase 2: Deployment & Verification**
   - [ ] Run mypy, bandit, the targeted pytest modules, and `uv run python tools/run_validation_gates.py` (`REQ-003`; `scripts/agent/commands/utils.py`).
   - [ ] Hand off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision (`REQ-002`; `scripts/agent/commands/cmd_context.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/commands/utils.py` | Type check and unit | `uv run mypy` and `uv run pytest tests/agent/commands/test_command_arg_parsing.py` | No new error or ignore; runtime cases pass. |
| `scripts/agent/commands/` | Static security | `uv run bandit -q -r scripts/agent/commands -c pyproject.toml` | No B101. |
| The two handlers | Unit | `uv run pytest tests/agent/commands/test_agent_cmd_session.py` | Existing `/session list` tests pass. |
| Changed `scripts/` lines | Coverage | `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` | diff-cover at or above 90% on changed lines. |

## Risks
- **Risk**: mypy resolves a call that passes `default=` as a variable of type `int | None` to the `int | None` overload and a handler loses its narrowing. → **Mitigation**: Both handlers pass a literal `int`; the scan of the four call sites found no variable default.
- **Risk**: A future caller passes `default=None` explicitly and expects `int`. → **Mitigation**: The second overload types it as `int | None`, which is accurate.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Typing change: overloads and the two assert deletions | Completed | — | 20261221-195000 | Documents 01-03 executed in order (overloads first, then the two assert deletions by text lookup); ruff format joined the overload signatures, accepted. |
| 2 | Deployment and verification | Completed | — | 20261221-195000 | No deploy.sh change (typing only). Reference-table gate forced regeneration of registry/manifests/agent_api.yaml and docs/23_agent/agent_14_reference-api-subpackages-generated.md, recorded as validation finding. mypy/bandit clean, assert scan empty; targeted 46 passed; batch-end full suite 20303 passed, diff coverage 100%; gates Pass. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-103552_01_scripts_agent_commands_utils.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261221-103552_02_scripts_agent_commands_cmd_context.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261221-103552_03_scripts_agent_commands_cmd_session.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-031938_cmdrev004_command-assert-narrowing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-095448
- **Evidence revision**: 9f687a55ed489b2de5dddf1718ef1e8cead41e42
- **Related target files**: `scripts/agent/commands/utils.py`, `scripts/agent/commands/cmd_context.py`, `scripts/agent/commands/cmd_session.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent (signature route); AI Implementation Instruction | `scripts/agent/commands/utils.py` | 1, 2 | AC-1, AC-3 | `tests/agent/commands/test_command_arg_parsing.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes 2; Acceptance Criteria 1 | `scripts/agent/commands/utils.py` | 1, 2 | AC-1, AC-3 | `tests/agent/commands/test_command_arg_parsing.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes 1; Acceptance Criteria 1 | `scripts/agent/commands/cmd_context.py` | 1, 2 | AC-2, AC-4 | `tests/agent/commands/test_command_arg_parsing.py` | Confirmed by repository evidence |
| REQ-004 | Constraints (validation behavior unchanged) | `scripts/agent/commands/cmd_context.py` | 1, 2 | AC-2, AC-4 | `tests/agent/commands/test_command_arg_parsing.py` | Explicit in issue |
| REQ-002 | Required Changes 1; Acceptance Criteria 1 | `scripts/agent/commands/cmd_session.py` | 1 | AC-2, AC-4 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-004 | Constraints (validation behavior unchanged) | `scripts/agent/commands/cmd_session.py` | 1 | AC-2, AC-4 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-103552 -->
