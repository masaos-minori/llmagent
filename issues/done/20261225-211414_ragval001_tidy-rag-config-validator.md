# Tidy RagConfigValidator's removed-key and template checks

## Priority
Low

## Summary
Remove a no-op method, merge two copies of the removed-key check, and report every bad template.

## Background
N/A: covered by Summary

## Problem
- `_extract_rag_section` returns its argument.
- `_check_removed_semantic_cache_keys` and `_check_removed_rag_delegation_keys` differ only in key set and hint.
- `_check_prompt_template_types` returns on the first bad template, unlike the other checks.

## Reason for Change
Indirection and duplication in a startup gate.

## Implementation Intent
One table of removed key sets with hints and one loop.

## Target Files or Areas
- `scripts/shared/config_validator.py`
- `tests/shared/test_config_validator.py`

## Required Changes
- Delete `_extract_rag_section`.
- Merge the removed-key checks.
- Return one error per bad template.

## Constraints
Same keys rejected with the same messages.

## Acceptance Criteria
- Existing messages are unchanged.
- Two bad templates produce two errors.

## Testing Expectations
`uv run pytest tests/shared tests/rag`, ruff, mypy.

## Documentation Impact
N/A: no documented behaviour changes.

## Out of Scope
- Numeric ranges and capacity checks.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep the public `validate` signature.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-211414
- **Related target files**: `scripts/shared/config_validator.py`, `tests/shared/test_config_validator.py`

## Verification (2026-12-25)
- Confirmed: `_extract_rag_section` returns its argument, the two key checks differ only in keys and hint, the template check returns early.
