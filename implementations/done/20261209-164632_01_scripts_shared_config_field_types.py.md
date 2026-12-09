## Goal
Add the shared helper `reject_removed_keys` (new) so the Shell, Git, and GitHub parsers reject the removed `audit_log_path` key with one message that names the key and says it was removed (`REQ-002`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 1 of the Plan; no earlier row. `ConfigFieldTypeError`, `RULE_UNKNOWN_KEY`, and `reject_unknown_keys` already exist in this module and are reused (checked in Step 3a).
- The module is 10563 B, under the 32768 B gate (`tools/check_module_size.py`); about 20 added lines keep it under.
- The module defines no `__all__`, so the new function needs no export entry.

## Design decisions
- The signature mirrors `reject_unknown_keys`: `reject_removed_keys(payload, removed_keys, *, section='')`, so a caller passes the same `section` string to both helpers.
- It raises `ConfigFieldTypeError` with the rule name of `RULE_UNKNOWN_KEY` (`unknown_key`), field path `<section>.<key>`, and a message that states the key was removed; it never carries the value (Plan D1).

## Alternatives considered
Use `reject_unknown_keys` for Git and GitHub: rejected in Plan D1, because it needs the full declared key set of two parsers that accept many keys today (a strictness change beyond this Issue) and its message does not say the key was deleted.

## Implementation
### Target file
`scripts/shared/config_field_types.py`

### Procedure
1. Add `reject_removed_keys` (new) directly after `reject_unknown_keys`.
2. Add its unit cases to the companion test file (below).

### Method
- Signature: `def reject_removed_keys(payload: Mapping[str, object], removed_keys: Iterable[str], *, section: str = "") -> None`.
- Body: `removed = set(removed_keys)`; for each `key` in `payload` that is in `removed`, build `field_path = f"{section}.{key}" if section else str(key)` and raise `ConfigFieldTypeError(field_path, RULE_UNKNOWN_KEY.name, f"config key {key!r} was removed" + (f" in {section}" if section else "") + "; delete it from the configuration file")`.
- Docstring: one summary line plus the rule that the error names the key and never its value (same wording style as `reject_unknown_keys`).

### Details
- The check iterates the payload, not `removed_keys`, so the first removed key in file order is reported, which matches `reject_unknown_keys`.
- No other function in the module changes; `apply_field_rule` and the strict primitives are untouched.

### Companion test files
- `tests/shared/test_config_field_types.py`
  - Procedure: Import `reject_removed_keys` (new) in the existing import list and add `class TestRejectRemovedKeys` (new) after `TestRejectUnknownKeys` with cases: an absent key passes; a present key raises `ConfigFieldTypeError` whose `rule` is `unknown_key` and whose `field_path` is `<section>.<key>`; the message names the key and contains `removed`; the section qualifies the message; the message excludes the value (reuse `SECRET` and `_message`).
  - Validation: `uv run pytest tests/shared/test_config_field_types.py -v`

## Compatibility considerations
Additive: a new public function; no existing behavior changes. A caller that stops calling it loses only the removed-key message.

## Security considerations
The message names the key only. A removed key can hold a path or a token, so the value is never echoed (REQ-002, AC-2); the companion test pins this.

## Rollback considerations
N/A: revert the commit; no caller exists until rows 4, 13, and 18 land.

## Validation plan
- `uv run pytest tests/shared/test_config_field_types.py -v`
- `uv run ruff format --check scripts/shared/config_field_types.py tests/shared/test_config_field_types.py`, `uv run ruff check` on both, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `uv run python tools/check_module_size.py` (the module stays under the gate)

## Completion criteria
- `reject_removed_keys` (new) exists with the signature above and raises `ConfigFieldTypeError` naming the key and saying it was removed.
- The new cases pass and no existing case changes.

## Out of Scope
Calling the helper from the three parsers (rows 4, 13, 18); any change to `reject_unknown_keys`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `reject_removed_keys` (new) to the module | Completed | 20261210-001734 | 20261210-001734 | Closed 2026-12-10 in memo3 batch: Phase 1-2 landed; targeted pytest 371+128 passed; ruff/mypy/module-size/lint-imports/config-comment gates clean |
| 2 | Add `TestRejectRemovedKeys` (new) to the companion test file | Completed | 20261210-001734 | 20261210-001734 | Closed 2026-12-10 in memo3 batch: Phase 1-2 landed; targeted pytest 371+128 passed; ruff/mypy/module-size/lint-imports/config-comment gates clean |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-001734 | 20261210-001734 | Closed 2026-12-10 in memo3 batch: Phase 1-2 landed; targeted pytest 371+128 passed; ruff/mypy/module-size/lint-imports/config-comment gates clean |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `scripts/shared/config_field_types.py`, `tests/shared/test_config_field_types.py`
