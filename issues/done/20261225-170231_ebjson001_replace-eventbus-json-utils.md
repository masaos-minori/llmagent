# Use the shared JSON helpers in EventBus

## Priority
Medium

## Summary
Delete `scripts/eventbus/json_utils.py` and use `shared.json_utils`, including for the retry timestamp built in `dlq.py`.

## Background
The module says it exists to avoid importing from `shared`. `.importlinter` contract `eventbus-is-isolated` allows `eventbus -> shared`, and EventBus already imports `shared.config_loader` and `shared.schema_fingerprint`. `plans/done/20261216-202059_flowrev005_own-iso-timestamp-format.md` left this decision (UNK-01) to the EventBus batch.

## Problem
`dumps()` and `now_iso()` duplicate the shared helpers with the same options and format, and `dlq._iso_after()` repeats the format string a third time although its values are compared lexicographically with `now_iso()` output.

## Reason for Change
Two owners of a lexicographically compared timestamp format can drift apart and break outbox scheduling.

## Implementation Intent
Import `dumps` and `now_iso` from `shared.json_utils`, format the retry time with `format_iso_utc()`, and delete the local module.

## Target Files or Areas
- `scripts/eventbus/json_utils.py`
- `scripts/eventbus/` modules that import it
- `tests/eventbus/test_eventbus_json_utils.py` and tests importing `now_iso`
- `docs/41_db/db_02_architecture_and_schema-schema-reference.md` (timestamp note)
- `docs/24_eventbus/eventbus_08_reference_api.md` (generated reference)

## Required Changes
- Switch imports to `shared.json_utils` (keep the `json_dumps` aliases).
- Use `format_iso_utc()` in `dlq._iso_after()`.
- Delete the local module and its test file; keep any format assertion not already covered by `tests/shared`.
- Update the timestamp note and regenerate the EventBus reference with `tools/generate_reference_table.py`.

## Constraints
- Serialized JSON and timestamp strings are byte-identical, including `option=None` handling.

## Acceptance Criteria
- `rg -n 'eventbus.json_utils|eventbus/json_utils' scripts tests docs/24_eventbus docs/41_db` returns no hit.
- `rg -nF '%Y-%m-%dT%H:%M:%SZ' scripts/eventbus --glob '*.py'` returns no hit.
- `uv run pytest tests/eventbus tests/shared`, lint-imports, mypy, and `tools/generate_reference_table.py --check` pass.

## Testing Expectations
- Run the focused tests above.

## Documentation Impact
Required: the timestamp note and the generated EventBus API reference.

## Out of Scope
- The `orjson` call in `route_helpers.py` and stored timestamp formats.

## Dependencies
`ebcol001` (filed the same day) edits the same repository modules; implement it first.

## Unresolved Questions
Assumption: no deployment runs EventBus without `scripts/shared`; the service already imports from it.

## AI Implementation Instruction
Do not change serialization options.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-170231
- **Related target files**: `scripts/eventbus/json_utils.py`, `scripts/eventbus/` modules that import it, `tests/eventbus/test_eventbus_json_utils.py` and tests importing `now_iso`, `docs/41_db/db_02_architecture_and_schema-schema-reference.md` (timestamp note), `docs/24_eventbus/eventbus_08_reference_api.md` (generated reference)
