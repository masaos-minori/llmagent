## Goal
- State the five `tool_concurrency_limits` admission cases as one decision table in `scripts/shared/tool_transport_invoker.py`, and refuse a limit value that is not an `int` at construction time instead of failing at the first dispatch, without changing any admission case's behavior.

## Scope
**Release unit**: admission contract and its pins

- The module docstring decision table (`REQ-001`), the construction-time value-type refusal (`REQ-002`), and the unchanged admission semantics (`REQ-003`, `UNK-01`).

## Assumptions
- The invoker receives `concurrency_limits` already typed as `dict[str, int]` by the config path, so the refusal is a defensive check for values that bypass the config rule, not a replacement for the config-layer validator (Plan Assumptions).
- `scripts/agent/factory.py` is the only production caller that passes `concurrency_limits`; it passes the typed config dict, so no production call site raises at construction.
- The unlimited mode for a zero or negative value stays as implemented: its approval is an open owner decision (`UNK-01`), so this document changes no admission behavior.

## Design decisions
- Reuse the single declared-type implementation: validate each limit value with `strict_int` from `scripts/shared/config_field_types.py` (`:99-107`), which rejects `bool` even though it is an `int` subclass, rejects `float` and `str`, and raises `ConfigFieldTypeError` — a `ValueError` subclass (`scripts/shared/config_field_types.py:57`) — naming the field path and the received type name and never the value (the message shape at `scripts/shared/config_field_types.py:73-80`). This keeps one type rule across the config path and the invoker instead of restating it.
- Field-path shape for a mapping item follows the existing convention at `scripts/shared/config_field_types.py:200`: the key is quoted into the path, so the raised message reads as a `tool_concurrency_limits` entry path with the server key, the label `int`, and the received type name.
- Refuse at construction: the check runs in `__init__` before any transport is built and before any dispatch, which is the earlier moment `REQ-002` requires. Dict insertion order decides which malformed value is reported first.

## Alternatives considered
- Validate inside `_ensure_semaphores`: rejected because lazy setup runs at the first dispatch, which is exactly the failure moment `REQ-002` removes.
- Reject non-positive values: rejected because the unlimited mode is documented and tested and its approval is an open owner decision (`UNK-01`, `REQ-003`); only the value type moves earlier.
- Raise `TypeError` instead: rejected because the shared config rule raises `ConfigFieldTypeError` (`ValueError`) and consumers already handle `ValueError` from config-shaped refusals; a second exception class would split one contract.
- Inline `isinstance` guard without `strict_int`: rejected because `scripts/shared/config_field_types.py` is the module whose stated purpose is one implementation of the declared-type rules shared by every boundary; duplicating the rule here would drift.

## Implementation
### Target file
`scripts/shared/tool_transport_invoker.py`

### Procedure
- Extend the module docstring with the decision table for the five admission cases (`REQ-001`): configured positive caps that server at the configured value; no entry gets the process-wide ceiling `DEFAULT_PER_SERVER_CONCURRENCY` (`:38`); `0` opts out and stays unlimited with one warning per key; a negative value opts out and stays unlimited with one warning per key; a key naming no configured server is reported once at construction and never applied. State that this is the shared-layer rule and that the canonical statement of the cases lives in the agent configuration page.
- Add `self._validate_concurrency_limits()` as the first statement after the `self._concurrency_limits` assignment (`:62`), before the unknown-key warning block (`:65-72`) and before the transport construction loop (`:76-82`).
- Add the private static method `_validate_concurrency_limits` (new) next to `_ensure_semaphores`: for each key and value in the limits mapping, call `strict_int(value, ...)` with the item field path built from the key; the first malformed value raises before `__init__` completes. Import `strict_int` from `shared.config_field_types`.
- Extend the `__init__` docstring, which already states the cap, ceiling and opt-out semantics (`:54-58`), with one sentence: a limit value that is not an `int`, including `bool` and `float`, is refused at construction.
- Leave `_ensure_semaphores` (`:105-134`), the `<= 0` unlimited warning branch (`:119-124`), the unknown-key warning block (`:65-72`), and the gate chain (`:320-385`) unchanged.

### Method
- Additive: one validation call in `__init__`, one private static validator method, one import, and docstring statements. No signature changes, no gate reordering, no semaphore-semantics change.
- The validator takes the value as `object` through `strict_int`, so the defensive branch stays reachable for mypy even though `_concurrency_limits` is declared `dict[str, int]`.

### Details
- `strict_int` rejects a `bool` because `False` silently enters the `<= 0` unlimited branch today and `True` becomes a semaphore of 1; it rejects `float` because `dict[str, int]` declares integers and a fractional semaphore bound is not part of the contract (Plan Design D2).
- The raised message names the key path, the label `int`, and the received type name (`bool`, `float`, `str`); it never includes the value, which can carry paths or tokens (`scripts/shared/config_field_types.py` module docstring, `REQ-011` of that module and Plan `REQ-002`).
- Coverage: the validator loop and its call site are new lines that must be exercised by the refusal pins in `tests/shared/test_tool_transport_invoker.py` (Plan Risk: the file baseline 0.9779 with uncovered lines 96, 97, 363 must not grow).

## Compatibility considerations
- Behavior change is only the moment a malformed value fails: construction instead of the first dispatch (`scripts/mcp_servers/mdq/search.py` is the second importer and passes typed config values; unaffected).
- Existing pins in `tests/shared/test_tool_transport_invoker.py` — zero-as-unlimited (`:433`), positive bound (`:163`), default ceiling (`:502`), override (`:509`), zero opt-out (`:514`) — must keep passing unchanged.
- No import-layer change: the new import is `shared` to `shared`, inside the `shared-is-leaf` contract.

## Security considerations
- The no-echo rule (key and type only, never the value) prevents a configured value that carries a token or path from reaching a log or an exception message.
- No dynamic execution, subprocess or secret handling is touched; bandit findings for this file stay unchanged.

## Rollback considerations
- The change is additive: removing the `self._validate_concurrency_limits()` call, the private static method `_validate_concurrency_limits` (new), the import and the docstring additions restores the previous state exactly; admission semantics were never changed, so no data or configuration migration is involved.

## Validation plan
- `uv run pytest tests/shared/test_tool_transport_invoker.py` — passes; refusal at construction asserted by the new pins in the companion test row.
- `uv run python tools/check_docstrings.py` after touching `scripts/` — no new finding.
- `uv run ruff format && uv run ruff check && uv run mypy && uv run lint-imports` — clean; 10 contracts kept, `shared-is-leaf` KEPT.
- `uv run bandit -r scripts/ -c pyproject.toml` — stays at the recorded ceiling (44 low, 0 medium at the current HEAD; see the Plan Step 3a note).
- `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` — the new refusal branch is covered.

## Completion criteria
- AC-01: the five admission cases are stated once in the module with one meaning each and no case's behavior changed; the missing approval of the unlimited mode is reported as an open owner decision.
- AC-02: a non-`int` value, including `bool` and `float`, is refused before any dispatch, with the key and received type named and the value not echoed.
- AC-03: configuration, runtime, tests and design agree on the contract for the five cases and for the value type.

## Out of Scope
- The config-layer value-type rule for `tool_concurrency_limits` is recorded as a handoff to its owner (`REQ-010`): the mapping checks in `scripts/agent/config_section_builders.py` (`:229-230`) and `scripts/agent/services/typed_validators.py` (`:66-71`) stay authoritative per `rules/coding.md`, and neither file is edited here.
- The approval of the unlimited mode (`UNK-01`) and any behavior change to positive, absent, zero, negative or unknown-key admission (`REQ-003`).
- `scripts/shared/transport_dto.py` (`REQ-011`) and any agent-layer file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-034035 | 20261211-034035 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261211-034035 | 20261211-034035 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-034035 | 20261211-034035 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-034035 | 20261211-034035 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: `issues/done/20261204-102137_shared003_concurrency-health-error-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-154151_shared003_concurrency-health-error-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-005512
- **Related target files**: `scripts/shared/tool_transport_invoker.py`
