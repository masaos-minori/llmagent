## Goal

Extend `tests/shared/test_logger.py` with redaction cases for exception text and the `_require_str` argument-validation path (REQ-012; AC-06 and AC-11).

## Scope
**Release unit**: value-free message shape and its assertions

Test-only change in `tests/shared/test_logger.py`. Covers `implementations/20261211-001217_06_scripts_shared_logger.py.md`.

## Assumptions

- The module already reads log files written under the test log directory, as `tests/shared/test_logger.py:72-83` and `:277-284` show; reuse that pattern rather than capturing streams.
- `register_secret` is imported at `:22-24`, and `:246-272` already pins registered-value redaction for plain messages, Bearer patterns, and nested JSON messages.
- The secret registry is module-global (`scripts/shared/logger.py:33`), so each case must register a value no other case uses, as the existing cases do with distinct literals.

## Design decisions

- Pin coverage through the emitted file content in both modes, because the requirement is about what reaches the log file: one case per mode, plain and structured, each raising an exception whose text contains a registered secret and an unregistered value.
- The unregistered-value assertion is the confidentiality statement for `UNK-06`: coverage is value-based, so an unregistered value in exception text is NOT redacted and the test asserts it stays, which pins the scope rather than pretending otherwise.

## Alternatives considered

- Assert only that `Logger` accepts the new formatter: rejected because it pins nothing about coverage, which is what `REQ-009` is about.

## Implementation
### Target file
`tests/shared/test_logger.py`

### Procedure

- Add `test_registered_secret_in_exception_text_is_redacted_structured` (new): structured logger, `logger.exception(...)` from a raised exception containing a registered secret, assert the file line contains `***REDACTED***` in the `exc` field and not the secret.
- Add `test_registered_secret_in_exception_text_is_redacted_plain` (new): the same for the plain (non-structured) logger, asserting the appended traceback block is redacted.
- Add `test_unregistered_value_in_exception_text_is_preserved` (new): exception text with a value never registered stays verbatim, pinning the value-based scope.
- Add `test_context_field_secret_is_redacted` (new): `set_context(...)` with a registered secret in a context field, assert the emitted JSON line redacts it.
- Add `test_require_str_rejects_without_echoing_value` (new): `Logger(name="ok", log_file="")` raises `ValueError` whose message names `log_file` and does not contain the rejected value's surrounding content; assert an empty string label only.
- Keep the existing cases unchanged, including the `***REDACTED***` assertion at `:283`.

### Method

- Build the exception text with `raise ValueError(f"failed for {secret}")` inside a `try`, then `logger.exception("handler failed")`, matching how production code logs failures.
- Read the log file with `log_file.read_text(encoding="utf-8")`, as `:76` and `:277` already do.
- Keep each case's registered secret a distinct literal so the global registry cannot make one case pass because of another.

### Details

- For the plain-mode case, assert against the full formatted line: the stdlib appends the traceback through `formatException()`, which is the path that previously bypassed redaction (`scripts/shared/logger.py:133-134`).
- For the `_require_str` case, assert the message contains `log_file` and, for a non-empty invalid value such as `Path("/tmp/x")`, that the message contains no `/tmp/x` text.

## Compatibility considerations

- Test-only change; the `Logger` constructor signature is unchanged, so the 51 importers and the other 10 test files using this module are unaffected.
- The audit-emission plan's structured-log behavior (`tests/shared/test_logger.py` cases that already cover structured output) must keep passing unchanged.

## Security considerations

- These are the regression guards for AC-06: they fail if exception text again reaches a log file unredacted, and they also pin the deliberate limit of the rule.

## Rollback considerations

- Revert together with row `06`; reverting this row alone removes the only evidence of the coverage change.

## Validation plan

- `uv run pytest tests/shared/test_logger.py -v` after row `06` lands.
- `uv run pytest tests/agent tests/mcp_servers -k "log"` to confirm no consumer relied on unredacted exception text.
- `uv run ruff format && uv run ruff check` on the test module.

## Completion criteria

- Registered secrets are redacted in exception text in both plain and structured mode, in `exc` fields and in context fields.
- An unregistered value in exception text is preserved, and `_require_str` failures name the parameter without the value (`AC-06`, `AC-11`).

## Out of Scope

- Masking tool-result bodies or any value that was not registered.
- Changing `register_secret()` semantics or `scripts/mcp_config.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the new cases described in Implementation > Procedure | Completed | 20261211-030521 | 20261211-030532 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-030521 | 20261211-030532 |  |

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
- **Requirement ID**: `REQ-012` (new tests), `REQ-008` and `REQ-009` (the contracts the cases pin)
- **Source issue**: `issues/20261204-102136_shared001_config-isolation-secret-safety.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-143845_shared001_config-isolation-secret-safety.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-001217
- **Related target files**: `tests/shared/test_logger.py`
