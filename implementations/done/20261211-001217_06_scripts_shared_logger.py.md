## Goal

Make redaction coverage in `scripts/shared/logger.py` construction-based so formatted exception text passes the same redaction step as the message (REQ-009), and stop `_require_str` from echoing the supplied value (REQ-008).

## Scope
**Release unit**: value-free message shape and its assertions

- In scope: `_RedactionFilter` (`scripts/shared/logger.py:69-80`), `_require_str` (`:83-86`), `_JsonFormatter` (`:116-136`), and the plain-formatter construction in `Logger._configure_logger` (`:177-179`).
- Out of scope: the structured-log docstring example owned by `plans/done/20261203-092459_auditsql003_audit-emission-migration.md`, the audit store design, and `register_secret()`'s registered-value scope (`:58-61`, `scripts/mcp_config.py`).

## Assumptions

- The overlap recorded in the Plan's `Assumptions` is compatible: this row changes the filter and the formatters, not the audit-emission docstring example. Re-read the whole file before editing, because that plan already changed this module.
- Today no handler-level filter exists anywhere in `scripts/`: only `scripts/shared/logger.py:66` and `:174` add filters, both at logger level, so filter ordering cannot cover `formatException()` output (`:133-134`).
- Coverage stays value-based: only registered secrets and `_BEARER_RE` matches are replaced, so non-secret exception text is unchanged (`UNK-06`).

## Design decisions

- One module-level redaction helper `_redact()` (new) holds the rule (Bearer pattern plus every registered secret) and is used by the filter for the message and by both formatters for the emitted text, so handler and formatter order no longer determine coverage (D2).
- `_JsonFormatter` redacts the serialized line, which covers `msg`, the `exc` field and the context fields in one step, instead of redacting each field separately.
- The plain path gets `_RedactingFormatter` (new), a `logging.Formatter` subclass that redacts the fully formatted line, including the exception block the stdlib appends.
- The filter keeps mutating `record.msg` and clearing `record.args` unchanged: it still protects handlers that use a foreign formatter.

## Alternatives considered

- Register a handler-level filter after the formatter: rejected because handler and formatter ordering determines coverage, which is what `REQ-009` rules out.
- Redact only `entry["exc"]` inside `_JsonFormatter`: rejected because it leaves context fields and plain-text exception blocks uncovered, requiring a second rule.

## Implementation
### Target file
`scripts/shared/logger.py`

### Procedure

- Add `_redact()` (new) near `_BEARER_RE` at `scripts/shared/logger.py:32`: apply `_BEARER_RE.sub("Bearer ***REDACTED***", text)` then replace every value in `_SECRET_VALUES`.
- Rewrite `_RedactionFilter.filter` (`:72-80`) to assign `record.msg = _redact(record.getMessage())` and keep `record.args = ()`.
- In `_JsonFormatter.format`, return `_redact(formatted)` at `:135` so the serialized line, including `entry["exc"]` produced at `:134`, is redacted.
- Add `_RedactingFormatter` (new) after `_JsonFormatter`: subclass `logging.Formatter`, override `format()` to return `_redact(super().format(record))`.
- Use `_RedactingFormatter(self._FORMAT)` in place of `logging.Formatter(self._FORMAT)` at `:178`.
- Change the `_require_str` raise at `:86` to name only the parameter and the failure, e.g. `f"{name} must be a non-empty str"`.

### Method

- `_redact()` signature: `def _redact(text: str) -> str:`; read `_SECRET_VALUES` at call time so values registered after logger setup are covered.
- Keep `attach_redaction_filter()` (`:64-66`) unchanged; it still attaches `_RedactionFilter`.
- Do not change `Logger._FORMAT`, handler creation, the `OSError` fallback at `:181-186`, `set_context`, or `_ContextFilter`.

### Details

- `Logger.__init__` calls `_require_str` twice at `:152-153`; both raise sites benefit, and `Logger name` / `log_file` labels stay.
- Redacting the serialized JSON line keeps the JSON valid: the replacement literal `***REDACTED***` contains no JSON metacharacters.
- Existing behavior preserved: the replacement literal `***REDACTED***` is the same text `tests/shared/test_logger.py:283` already pins.

## Compatibility considerations

- 51 importers and 11 test files use this module; only output text changes, no public API.
- Tool-result pass-through behavior is unchanged: full-text tool results still reach the log except for registered secrets and Bearer matches (`docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` states this residual gap; row `16` updates the wording).
- The audit-emission plan's structured-log example in the module docstring is not touched.

## Security considerations

- Exception text can no longer carry a registered secret or a Bearer header into a log file or stderr, which today is the uncovered path (`:133-134`).
- `_require_str` no longer reflects a caller-supplied value into a message, closing the argument-validation echo.

## Rollback considerations

- Revert the commit together with row `13`, whose new assertions pin the covered behavior. Coverage regression is detectable only through those tests.

## Validation plan

- `uv run pytest tests/shared/test_logger.py` (row `13` adds registered and unregistered values in `exc`, nested JSON payloads, plain and structured paths, and the `_require_str` path).
- `uv run pytest tests/agent tests/mcp_servers -k "log"` for the consumer paths that emit exception text.
- `uv run ruff format && uv run ruff check && uv run mypy && uv run lint-imports` (`shared-is-leaf` KEPT).

## Completion criteria

- A registered secret and a non-registered value in exception text both reach the log redacted in structured and plain mode, and non-secret exception text is unchanged.
- `_require_str` failures name the parameter without the value.
- Both formatter paths emit text produced through `_redact()`, so coverage does not depend on filter or handler ordering.

## Out of Scope

- Extending redaction beyond registered values and Bearer patterns (for example regex-masking tool result bodies).
- The audit-emission migration example and the audit store design.
- Registering additional secrets: `register_secret()` semantics are unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-read the whole module for the audit-emission overlap recorded in the Plan | Completed | 20261211-030520 | 20261211-030532 |  |
| 2 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-030520 | 20261211-030532 |  |
| 3 | Run the paired test procedure `implementations/20261211-001217_13_tests_shared_test_logger.py.md` | Completed | 20261211-030520 | 20261211-030532 |  |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-030520 | 20261211-030532 |  |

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
- **Requirement ID**: `REQ-008` (argument validation without value echo), `REQ-009` (redaction coverage by construction, exception text included)
- **Source issue**: `issues/20261204-102136_shared001_config-isolation-secret-safety.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-143845_shared001_config-isolation-secret-safety.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-001217
- **Related target files**: `scripts/shared/logger.py`
