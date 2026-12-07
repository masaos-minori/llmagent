## Goal
Create the tests for the Writer configuration loader, its defaults and the shipped file (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit
One new test file.

## Assumptions
- The Plan's phases apply in order (protocol and configuration, server and entry point, client Writer and bindings, service scripts, documents, verification), so a row may rely on every earlier row of the Plan.
- The shipped-file case reads `config/audit_writer.toml` from the repository root and so needs the configuration row applied.

## Design decisions
- Cover each key's validation and the shipped values; avoid asserting incidental formatting.

## Alternatives considered
N/A: standard unit test module.

## Implementation
### Target file
`tests/audit_store/test_writer_config.py` (new)
### Procedure
1. Create `tests/audit_store/test_writer_config.py` with cases: the shipped file loads with the approved values (store path, frame 16384, queue 256, timeout 5, empty allow-list); an unknown key, a non-positive limit, a negative uid and a missing file are each refused with `WriterConfigError`; the path resolves from the argument, then the environment variable, then the default; an empty allow-list yields the effective uid.
2. Use `tmp_path` for the temporary files and `monkeypatch` for the environment.

### Method
Plain pytest with `tmp_path` and `monkeypatch`.

### Details
- The module follows the layout of the neighbouring `tests/audit_store/` files.

## Compatibility considerations
N/A: test-only.

## Security considerations
N/A: test-only.

## Rollback considerations
N/A: revert the commit (new file).

## Validation plan
- `uv run ruff format`, `uv run ruff check` and `uv run mypy` on the file.
- `uv run pytest tests/audit_store/test_writer_config.py -q` with at least one collected test.
- `git add -N` the new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The tests cover the shipped values and every refusal and pass (REQ-002).

## Out of Scope
- The loader and the configuration file (their own rows).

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
- **Requirement ID**: REQ-002 (tests for the Writer configuration)
- **Source issue**: `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-095623_auditwriter001_audit-writer-process-ipc.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-102141
- **Related target files**: `tests/audit_store/test_writer_config.py`
