# Flatten path-value coercion in tool policy

## Priority
Low

## Summary
Flatten `tool_policy._iter_path_arg_values` (nesting depth 6) by extracting a
`_coerce_path_value(key, val)` helper that raises `_NotInspectablePathValueError` for
non-conforming values; the generator body becomes one loop with `yield from`.
Behavior-preserving, including the exact error messages.

## Background
- `scripts/agent/tool_policy.py:203-230`: the generator yields each inspectable path value
  under the given resource-scope keys; a value that is neither a non-empty `str` nor a
  `list` of non-empty `str` raises `_NotInspectablePathValueError` so callers fail closed
  (docstring contract).
- Nesting depth 6 (custom AST metric, measured 2026-12-24; code reading confirms):
  `for key` loop, then the type branch (`str` / `list` / other), then the element loop, then
  the element type branch, then the empty-string check.
- Callers are all inside the same module (grep 2026-12-24): `tool_policy.py:356`, `:524`,
  `:532` — risk classification and path inspection. The fail-closed contract is
  security-relevant: an uninspectable value must raise, never skip silently.
- The two raise sites carry distinct messages (`list element {item!r} is not a string` and
  `value {val!r} is neither a string nor a list of strings`), which existing tests pin.

Adversarial verification (2026-12-24):
- The Issue says existing tests pin both messages; none does.
- The Issue's line numbers are stale: the function is near line 307 and its callers near lines 474, 648, and 656.
- A helper returning a list would raise before yielding earlier elements; a generator keeps the order.

## Problem
The fail-closed contract — two distinct raise sites plus the skip semantics for `None` and
empty strings — is spread across a deeply nested loop body. Auditing "which inputs raise"
requires tracking three levels of branching, and a small change to the accepted shapes risks
silently altering the skip semantics or a raise condition.

## Reason for Change
Readability of a security-adjacent contract at minimal cost: the coercion logic gets one
named home per value, and the generator keeps only key iteration, the `None` skip, and the
yield. No behavior change is intended.

## Implementation Intent
- Add `_coerce_path_value(key: str, val: Any) -> list[str]`: returns `[]` for `None`;
  `[val]` for a non-empty `str`; every non-empty `str` element for a `list`, raising on the
  first non-string element with the current message `f"{key}: list element {item!r} is not a
  string"`; raises with the current message `f"{key}: value {val!r} is neither a string nor
  a list of strings"` for any other type.
- The generator body becomes: `for key in keys:` / `yield from _coerce_path_value(key,
  args.get(key))`.
- Both functions stay module-private; `_NotInspectablePathValueError` is unchanged.

## Target Files or Areas
- `scripts/agent/tool_policy.py`
- `tests/agent/test_tool_policy.py` and `tests/agent/test_tool_policy_comprehensive.py`
  (reuse as characterization)

## Required Changes
- Add `_coerce_path_value`; rewire `_iter_path_arg_values`; keep the docstring contract
  (fail-closed, skip semantics) attached to the code that implements it.

## Constraints
- Behavior-preserving: identical yield order, identical skip semantics (`None`, empty
  strings), identical raise types and exact messages. Read the existing tests that pin the
  messages before implementing.
- No changes to `_NotInspectablePathValueError` or to any caller.
- Single-file source change; no public API change.

## Acceptance Criteria
- The generator body is a single loop, and no nesting deeper than two levels remains in the
  coercion path (verified by inspection; analysis baseline: depth 6).
- `tests/agent/test_tool_policy.py` and `tests/agent/test_tool_policy_comprehensive.py`
  pass with no edits to existing expectations.
- ruff and mypy clean; full validation sequence per `rules/toolchain.md`.

## Testing Expectations
- Characterization: the two existing tool_policy suites pass before and after unchanged.
- New tests are not required (behavior is identical); add one only if an uncovered raise
  path is found while reading the suites.
- Manual verification: none.

## Documentation Impact
None expected: module-private helper reshaping with no contract change.

## Out of Scope
- `_special_case_risk` (radon C(13)) and any other `tool_policy.py` complexity.
- The resource-scope key derivation (`tool_policy.py:197-200`).
- Callers of `_iter_path_arg_values` (L356, L524, L532).

## Dependencies
N/A: none. Sibling check (2026-12-24, `uv run python tools/view_workitem.py list --dir all
--target tool_policy.py`): only archived implementation procedures reference the file;
`issues/` and `plans/` contain no open item targeting it.

## Unresolved Questions
- Whether the `None` skip lives in the generator or inside `_coerce_path_value` (returning
  `[]`): implementation choice; both satisfy the acceptance criteria.

## AI Implementation Instruction
Keep the change minimal and confined to `scripts/agent/tool_policy.py`. Preserve yield
order, skip semantics, and both error messages exactly. If an existing test expectation
would need editing, stop and report rather than editing it — that would indicate a behavior
change, which is out of scope. Do not implement out-of-scope items.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-105246
- **Related target files**: scripts/agent/tool_policy.py, tests/agent/test_tool_policy.py, tests/agent/test_tool_policy_comprehensive.py