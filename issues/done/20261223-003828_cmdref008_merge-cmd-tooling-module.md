# Merge cmd_tooling into the debug mixin module

## Priority
Low

## Summary
Fold scripts/agent/commands/cmd_tooling.py into the sibling scripts/agent/commands/cmd_debug.py.

## Background
ADR-019 lists scripts/agent/commands/cmd_tooling.py as an approved merge candidate with scripts/agent/commands/registry.py as the target. Each merge needs per-candidate owner approval. The earlier cmdrev batch re-verified the candidate and executed no merge.
Verification (2026-12-23, adversarial re-check): Corrected; the registry.py target is rejected.
- The size and single importer are confirmed, and ADR-019 lists registry.py as the target only because it is that importer.
- docs/23_agent/agent_07_03 states that CommandRegistry is responsible only for dispatching and that command implementations are distributed among mixin classes. Moving /plan into registry.py breaks that.
- ADR-019 Assumptions allow a sibling consolidation at per-candidate approval. /plan and /debug are both session mode toggles, and keeping both classes leaves the pinned mixin counts unchanged.

## Problem
Explicit in code (rg, 2026-12-23): the file is under 2 KB, holds only _ToolingMixin, and has one production importer. The merged file stays well under the 32768-byte gate.

## Reason for Change
The owner asked for small files to be considered for merging.

## Implementation Intent
Move _ToolingMixin unchanged into cmd_debug.py next to _DebugMixin, adjust that module's docstring to cover both toggles, and retarget the two imports.

## Target Files or Areas
- scripts/agent/commands/cmd_tooling.py
- scripts/agent/commands/cmd_debug.py
- scripts/agent/commands/registry.py
- tests/agent/commands/test_agent_cmd_tooling.py
- tools/test_taxonomy_baseline.txt (only if the test file is renamed or removed)

## Required Changes
- Move _ToolingMixin and delete the module.
- Update the import and the mixin map comment in registry.py and the test import.
- Regenerate manifests and reference tables; do not hand-edit them.

## Constraints
Behavior must not change. Keep both mixin classes. Owner approval is required by ADR-019 before the merge.

## Acceptance Criteria
- The module is gone and rg finds no old path in code or tests.
- tools/check_module_size.py and lint-imports pass.

## Testing Expectations
uv run pytest on the affected test modules, uv run ruff check, uv run mypy --no-namespace-packages scripts/ tests/eventbus tools, PYTHONPATH=scripts uv run lint-imports, and uv run python tools/run_validation_gates.py.

## Documentation Impact
Path references in docs/23_agent generated tables; record the merge per ADR-019.

## Out of Scope
Other ADR-019 candidates.

## Dependencies
Do after issues/20261223-003821_cmdref001_debug-command-wrong-loggers.md, which rewrites cmd_debug.py.

## Unresolved Questions
Recommended option: approve this merge. ADR-019 requires a per-candidate owner approval; this recommendation is not that record. The implementer records the approval in the plan, citing the owner's instruction, before moving code. Rejected options: registry.py as the target (above); leaving the file as it is, which remains acceptable if the owner prefers one command per module.

## AI Implementation Instruction
Record the approval first, then move the class unchanged.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003828
- **Related target files**: scripts/agent/commands/cmd_tooling.py, scripts/agent/commands/cmd_debug.py, scripts/agent/commands/registry.py, tests/agent/commands/test_agent_cmd_tooling.py, tools/test_taxonomy_baseline.txt

## Decision
Decided 2026-12-23: do not merge. No code change and no Plan.

- The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choice below is adopted under that instruction; it is not an individually given approval.
- Options: (A) merge into `cmd_debug.py`, the sibling target the Issue recommends; (B) merge into `registry.py`, the target in the ADR-019 table; (C) keep `cmd_tooling.py`.
- Choice: C.
- Reason:
  - B breaks the documented rule that `CommandRegistry` only dispatches and command handlers live in mixins (rejected by the Issue as well).
  - A puts the `/plan` handler into a module named for debugging. `/plan` restricts which tools may run; `/debug` changes output verbosity. A reader looking for the tool restriction would not expect it in `cmd_debug.py`.
  - The `commands` package names a module per command group, and keeping both mixin classes (required by the Issue) means the merge removes only a file of about 1.3 KB and no coupling.
- Verified against current source: one production importer (`registry.py`); one test imports `_ToolingMixin` from `cmd_tooling`.
- Not done: ADR-019 still lists this module as a candidate with `registry.py` as the target; recording the rejection there is a documentation change that this no-action close does not make.
