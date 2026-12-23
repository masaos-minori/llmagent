# Merge token_display into cmd_context

## Priority
Low

## Summary
Fold scripts/agent/commands/token_display.py into its only production importer scripts/agent/commands/cmd_context.py.

## Background
ADR-019 lists scripts/agent/commands/token_display.py as an approved merge candidate with scripts/agent/commands/cmd_context.py as the target. Each merge needs per-candidate owner approval. The earlier cmdrev batch re-verified the candidate and executed no merge.
Verification (2026-12-23, adversarial re-check): Confirmed. The file is 1575 bytes with one production importer. plans/done/20261220-132013_cmdrev004_token-display-mro-coupling.md made TokenDisplay inherit MixinBase and left the merge open; moving the class unchanged keeps that decision. The pinned mixin count ignores TokenDisplay because its name does not end in Mixin.

## Problem
Explicit in code (rg, 2026-12-23): the file is under 2 KB, holds only TokenDisplay and _token_source_label(), and has one production importer. The merged file stays well under the 32768-byte gate.

## Reason for Change
The owner asked for small files to be considered for merging.

## Implementation Intent
Move TokenDisplay and _token_source_label() unchanged into cmd_context.py (do not inline the method into _ContextMixin), delete the module, and retarget imports.

## Target Files or Areas
- scripts/agent/commands/token_display.py
- scripts/agent/commands/cmd_context.py
- tests/agent/commands/test_cmd_context_refactor.py

## Required Changes
- Move TokenDisplay and _token_source_label() and delete the module.
- Update the test import of _token_source_label.
- Regenerate manifests and reference tables; do not hand-edit them.

## Constraints
Behavior must not change. Owner approval is required by ADR-019 before the merge.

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
Do after issues/20261223-003826_cmdref006_unused-diff-header-regex.md (same target file). cmdref005 was refuted and closed.

## Unresolved Questions
Recommended option: approve this merge. ADR-019 requires a per-candidate owner approval; this recommendation is not that record. The implementer records the approval in the plan, citing the owner's instruction, before moving code.

## AI Implementation Instruction
Record the approval first, then move the code unchanged.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003829
- **Related target files**: scripts/agent/commands/token_display.py, scripts/agent/commands/cmd_context.py, tests/agent/commands/test_cmd_context_refactor.py
