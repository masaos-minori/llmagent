# Split load_writer_config and derive the accepted keys from WriterConfig

## Priority
Low

## Summary
Shorten `load_writer_config` and stop listing the configuration keys twice.

## Background
`issues/done/20261224-205528_r2audit001_auditstore-code-quality.md` listed this function as too long, but its Plan (`plans/done/20261224-212437_r2audit001_auditstore-code-quality.md`) records that it was not split.

## Problem
`load_writer_config` (`writer_config.py:168`) is about 110 lines of repeated `_positive_int("key", raw.get("key", defaults.key))` calls, and `_KEYS` (`writer_config.py:60`) repeats every `WriterConfig` field name by hand.

## Reason for Change
A new key has to be added in three places, and a key missing from the loader body is silently ignored while still accepted.

## Implementation Intent
Derive `_KEYS` from `dataclasses.fields(WriterConfig)`; read the values through small grouped helpers (thresholds, paths, limits).

## Target Files or Areas
- `scripts/audit_store/writer_config.py`

## Required Changes
- Derive `_KEYS`.
- Split the loader so each field is read once and the key string is not written twice.

## Constraints
Accepted keys, defaults, error messages, and which error is raised first for a file with several bad values are unchanged.

## Acceptance Criteria
- `load_writer_config` is under 50 lines.
- A test asserts that the accepted keys equal the `WriterConfig` field names.

## Testing Expectations
Run `ruff check`, `ruff format --check`, `mypy`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run pytest tests/audit_store`.

## Documentation Impact
N/A: no configuration change

## Out of Scope
Value limits and defaults.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep the current validation order: store path, sampling interval, threshold values, pair checks, directories, remaining fields.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-165433
- **Related target files**: scripts/audit_store/writer_config.py
