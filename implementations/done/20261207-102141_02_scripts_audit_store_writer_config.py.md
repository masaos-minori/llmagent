## Goal
Create the configuration dataclass and loader for `config/audit_writer.toml` (REQ-002). New module; its tests are the standalone test row of the Plan.

## Scope
**Release unit**: N/A: not part of a release unit
One new module in `scripts/audit_store/`. The configuration file and the tests are their own rows.

## Assumptions
- The Plan's phases apply in order (protocol and configuration, server and entry point, client Writer and bindings, service scripts, documents, verification), so a row may rely on every earlier row of the Plan. The new module imports only the standard library, `orjson` and other `audit_store` modules, so the `audit_store` layer contract in `.importlinter` holds.
- Keys (approved values): `store_path` `/opt/llm/db/audit.sqlite`, max_frame_bytes 16384, queue_bound 256, request_timeout_seconds 5, allowed_uids an integer list defaulting to empty. The socket path is deliberately not a key (Plan Assumptions): clients cannot read this file.
- An empty allowed_uids means the Writer's own effective uid only, so no production uid is guessed.
- The path of the file follows the Event Bus precedent: an environment variable (AUDIT_WRITER_CONFIG_PATH) over a default (`scripts/eventbus/config.py` returns `Path(os.environ.get("EVENTBUS_CONFIG_PATH", ...))`).

## Design decisions
- A frozen dataclass WriterConfig and one loader function; unknown keys and wrong types are refused with a typed WriterConfigError, so a typo cannot silently weaken a limit.
- Defaults live in the dataclass so a missing optional key is explicit; `store_path` has a default but no client ever reads it.

## Alternatives considered
N/A: one configuration file with a typed loader follows the repository pattern for component configuration.

## Implementation
### Target file
`scripts/audit_store/writer_config.py` (new)
### Procedure
1. Create `scripts/audit_store/writer_config.py` with `DEFAULT_CONFIG_PATH` (new), `CONFIG_ENV_VAR` (new), the frozen dataclass `WriterConfig` (new), the exception `WriterConfigError` (new), `load_writer_config` (new) and `effective_allowed_uids` (new).
2. `load_writer_config(path=None)` resolves the path from the argument, then the environment variable, then the default; parses TOML with `tomllib`; validates every value; returns a WriterConfig.
3. `effective_allowed_uids(config)` returns the configured uids as a frozenset, or the Writer's effective uid when the list is empty.

### Method
Read the file as bytes, parse with the standard library, validate: positive integers for the three numeric limits, a non-empty string for `store_path`, non-negative integers for each uid. Raise WriterConfigError naming the key, never the value of a path or secret.

### Details
- The default timeout and frame limits come from the protocol module constants so the two stay aligned.
- A file that is missing is an error (the Writer needs its configuration), not a silent default.

## Compatibility considerations
N/A: new module; no existing caller.

## Security considerations
Validation refuses unknown keys and out-of-range limits; error messages name keys, not values; the allow-list default is the narrowest (own uid).

## Rollback considerations
N/A: revert the commit (new file).

## Validation plan
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on the new module.
- `uv run pytest tests/audit_store/test_writer_config.py -q` after the test row and the configuration row are applied.
- `uv run lint-imports`.
- `git add -N` the new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The loader returns a validated WriterConfig for the shipped file and refuses unknown keys and invalid values (REQ-002).
- No client-visible store path key is introduced (REQ-002).

## Out of Scope
- The configuration file itself and its tests (their own rows).
- Reading the file from any client process.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261207-110826 | 20261207-110826 | validated: ruff, mypy, bandit, lint-imports, targeted tests, full suite (1 inherited failure outside this plan), diff-cover 98% |
| 2 | Add or update tests per Validation plan | Completed | 20261207-110826 | 20261207-110826 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261207-110826 | 20261207-110826 |  |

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
- **Requirement ID**: REQ-002 (the Writer's own configuration loader)
- **Source issue**: `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-095623_auditwriter001_audit-writer-process-ipc.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-102141
- **Related target files**: `scripts/audit_store/writer_config.py`
