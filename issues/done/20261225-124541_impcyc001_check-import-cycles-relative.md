# check_import_cycles relative-import mis-resolution

## Priority
Medium

## Summary
`tools/check_import_cycles.py` resolves a relative import against the wrong package for the
`from . import name` form: the AST node carries `module=None`, so `resolve_target` at
`tools/check_import_cycles.py:70-78` returns the containing package instead of the referent, and a
package-internal cycle built with that form is hidden (exit `0`, no cycle line). The `from .b import y`
form resolves correctly. Decide the intended behavior with the owner, then fix the resolution or
re-document the deviation; the `module.endswith("__init__")` branch at `:73` is unreachable and should
go either way.

## Background
Measured during the `toolcheck001` companion-test cycle
(`plans/20261224-182309_toolcheck001_checker-companion-tests.md`, Problem and `UNK-01`), which filed
this Issue instead of freezing the behavior. `module_name` at `:36-42` strips `__init__.py` from the
module name, so the `module.endswith("__init__")` test at `:73` can never fire. For
`agent/pkg/a.py` and `agent/pkg/b.py` importing each other with `from . import b` / `from . import a`,
the scan produces the edges `agent.pkg.a -> agent.pkg` and `agent.pkg.b -> agent.pkg` and prints
`0 multi-node cycles among 3 agent.* modules` with exit `0`; with the `from .b import y` form the same
pair reports `cycle component: ['agent.pkg.a', 'agent.pkg.b']` with exit `1`. The companion module
`tests/tools/test_check_import_cycles.py` pins both forms plus the package-`__init__` case as
`@pytest.mark.characterization` defs, and the registry row for the checker in
`tools/TOOL_DESCRIPTIONS.md` now states the measured behavior.

## Problem
The docstring claim at `tools/check_import_cycles.py:12` — "relative imports are resolved against
their package" — holds only for the `from .b import y` form. The `from . import name` form resolves to
the containing package, which (a) hides a real package-internal cycle behind a self-referencing edge
into the package, and (b) makes the reported module set count the package instead of the referent. A
checker whose verdict depends on which of two equivalent import spellings a module happens to use is
not a trustworthy cycle gate.

## Reason for Change
The mis-resolution is now pinned and documented, but the pin freezes a defect: every future reader of
the characterization markers needs the owner's decision to know whether the behavior is intended. The
fix is small (compute the referent for `module=None` nodes from `node.level` and the importing
package's own name), so deciding sooner is cheap.

## Implementation Intent
Ask the owner which behavior is intended (the `UNK-01` question of the `toolcheck001` Plan): either fix
`resolve_target` so a `module=None` `ImportFrom` resolves to `<package>.<first imported name>` when the
importing file is a package `__init__.py` and to the sibling module otherwise, and delete the
unreachable `__init__` branch, or amend the docstring and registry row to record the limitation as
intended. Whichever is decided, update the three characterization pins in the same change: a fixed
checker turns them into contract pins (the hidden-cycle pair then reports its cycle), a confirmed
deviation keeps the markers and drops the follow-up reference.

## Target Files or Areas
- `tools/check_import_cycles.py` (`resolve_target` at `:70-78`, `module_name` at `:36-42`, docstring `:12`)
- `tests/tools/test_check_import_cycles.py` (the three `characterization` defs)
- `tools/TOOL_DESCRIPTIONS.md` (the `check_import_cycles.py` inventory row)

## Required Changes
- Record the owner decision (fix vs. re-document) in the Plan or this Issue's resolution.
- If fixing: resolve the `module=None` form against the AST of the importing file's own package; remove
  the unreachable `module.endswith("__init__")` branch; keep the composition-edge exclusion at `:81-82`
  unchanged.
- Update the three characterization pins and the registry row to match the decided behavior.

## Constraints
- The gated-scan exclusion of package-composition edges (`is_composition_edge` at `:81-82`) must not
  change: every package `__init__` importing its own submodule is composition, and the fix must not
  turn those into gated cycles.
- The live-tree run must stay exit `0`: the current `scripts/` tree has no cycle that the corrected
  resolution would newly expose; if it does, that is a real finding to report, not to suppress.
- No caller runs this checker automatically; the fix changes only hand-run verdicts.

## Acceptance Criteria
- The `from . import name` form resolves to the referent the fix decides on, and the pinned pair
  (`agent/pkg/a.py`, `agent/pkg/b.py`) produces the decided output with the companion test matching it.
- The `module.endswith("__init__")` branch is either deleted (fix) or documented as unreachable-but-kept
  (re-document).
- `uv run pytest tests/tools/test_check_import_cycles.py -q` passes and the live def
  `test_live_repository_scan_reports_no_multi_node_cycle` still exits `0`.
- `tools/TOOL_DESCRIPTIONS.md`'s `check_import_cycles.py` row matches the decided behavior and
  `uv run python tools/check_tool_descriptions_sync.py` reports `No issues found.`

## Testing Expectations
The three characterization defs in `tests/tools/test_check_import_cycles.py` are the regression
surface; they flip to contract pins if the checker is fixed. No new test module.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` inventory-row update; the checker docstring at `:12` if the fix changes
the resolution claim.

## Out of Scope
- Changing the composition-edge exclusion or the `info:` reporting.
- Running the checker from a gate or hook (that is a separate decision).
- The `check_procedure_mutations.py` exit-code deviations (tracked separately in `procmut001`).

## Dependencies
`plans/20261224-182309_toolcheck001_checker-companion-tests.md` (the Plan that filed this Issue and
holds the measurements); `issues/20261225-124541_procmut001_check-procedure-mutations-exit.md` (the
sibling characterization Issue, independent).

## Unresolved Questions
- Whether the `from . import name` mis-resolution is a defect to fix or a documented limitation: no
  issue, ADR, or test records a decision, and the docstring at `:12` claims the resolution holds. Needs
  owner confirmation; this Issue records the question, it does not assume the answer.

## AI Implementation Instruction
Read `tools/check_import_cycles.py` in full and the three characterization defs before changing
anything; the composition-edge exclusion bounds every fix. Do not re-pin what
`tests/tools/test_check_import_cycles.py` already pins, and keep the live def green. The owner decision
on the Unresolved Question must be recorded before the fix lands.

## Traceability
- **Workflow phase**: `code-implementation` (direct route, Phase 6 follow-up of the `toolcheck001` Plan)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261224-182309_toolcheck001_checker-companion-tests.md`
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-124541
- **Related target files**: `tools/check_import_cycles.py`, `tests/tools/test_check_import_cycles.py`, `tools/TOOL_DESCRIPTIONS.md`