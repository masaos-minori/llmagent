# Make the memory row mapper raise one clear error type for a bad `entities` value

## Priority
Low

## Summary
Simplify the helpers of `scripts/agent/memory/mapper.py` and report a malformed `entities` column as `MemorySchemaError` naming that column.

## Background
`row_to_event` converts `episodic_events` rows for both the store and the retriever. Its other field parsers raise `MemorySchemaError`, a `ValueError` subclass.

## Problem
- `_parse_tags` parses the `entities` column, but its messages say `tags`.
- A string that is not JSON escapes `_parse_tags` as `orjson.JSONDecodeError`, not `MemorySchemaError`, and without the field name.
- `_parse_importance` raises `TypeError` inside a `try` only to catch it and re-raise.
- `_opt_str_or_none` is an alias of `_opt_str_default(d, key, None)` with a second name for the same thing.

## Reason for Change
A corrupted row should say which field is bad, with the same error type as the other fields.

## Implementation Intent
Rename the parser after the column, wrap the decode error, and flatten the two other helpers.

## Target Files or Areas
- `scripts/agent/memory/mapper.py`
- `tests/agent/memory/test_mapper.py`

## Required Changes
- Rename `_parse_tags` to `_parse_entities` and name `entities` in its messages.
- Raise `MemorySchemaError` from the JSON decode error.
- Make `_parse_importance` a type check followed by one raise.
- Merge `_opt_str_or_none` into `_opt_str_default` with a `None` default.
- Add a test for a non-JSON `entities` string.

## Constraints
- Accepted inputs and the returned `EpisodicEvent` values do not change, including the `bool` handling of `importance`.
- `MemorySchemaError` stays a `ValueError`, so existing `except ValueError` handlers still match.

## Acceptance Criteria
- A non-JSON `entities` value raises `MemorySchemaError` mentioning `entities`.
- Existing mapper, store and retriever tests pass.

## Testing Expectations
`uv run pytest` on the affected test modules, then the full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
None: the mapper is internal.

## Out of Scope
The canonical schema, the retriever, and default values.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify each cited fact with `rg` before editing. Keep the diff to the listed files and their tests. Behavior-preserving: stop and report if a production caller or an observable difference appears.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-210328
- **Related target files**: `scripts/agent/memory/mapper.py`, `tests/agent/memory/test_mapper.py`
