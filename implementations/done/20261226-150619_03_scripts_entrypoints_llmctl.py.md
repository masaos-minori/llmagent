## Goal
Create the `llmctl` command table and its argument handling with the behavior of the LAUNCHER_PY heredoc of `deploy/build_llmctl_binary.sh` (`REQ-001`: same behavior per program name).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/entrypoints/llmctl.py` and its companion test `tests/entrypoints/test_entrypoints_llmctl.py`.

## Assumptions
- The heredoc holds 14 commands; six restrict the config before calling: `audit_store.writer_main` (`audit_writer.toml`), `db.schema_gate` and `db.archive_dir` (`agent.toml`), `rag.ingestion.crawler` (`crawler.toml`), `rag.ingestion.chunk_splitter` (`chunk_splitter.toml`), `rag.ingestion.ingester` (`ingester.toml`). In the heredoc the import comes first and _restrict helper second for these six; this procedure keeps that order.
- `db.create_schema` and `db.recovery_drill` call `cli_main`; the other twelve call `main`.

## Design decisions
- `COMMANDS` (new) maps the dotted module to a frozen dataclass `CommandEntry` (new) with the function name and the optional config; dotted names, not imported functions (Plan Design D2).
- `main` takes `argv: Sequence[str]`, the arguments after the program name, and returns an `int`; the behavior per argument is the heredoc's: no argument prints usage and returns 2; `-h`, `--help`, `--list` print usage and the sorted names and return 0; `--check-imports` imports every module and prints `llmctl: 14 modules import cleanly`; an unknown module prints `llmctl: unknown module '<name>' (see --list)` to stderr and returns 2; otherwise `sys.argv` becomes `[module, *rest]`, the handler runs, and `None` becomes 0 (Plan Design D3, D4).
- `import_targets` (new) returns the 14 dotted modules for `scripts/entrypoints/dispatch.py`.

## Alternatives considered
- One program name per module: rejected in the Plan (Design D3); four deploy scripts call `llmctl <module>`.

## Implementation
### Target file
`scripts/entrypoints/llmctl.py` (new)

### Procedure
1. Write the docstring (`scripts/entrypoints/llmctl.py — <description>`), `from __future__ import annotations`, and the imports `importlib`, `sys`, `dataclasses.dataclass`, `collections.abc.Sequence`, `typing.Final`.
2. Define `CommandEntry` (new): `@dataclass(frozen=True, slots=True)` with `func: str = "main"` and `config: str | None = None`.
3. Define `COMMANDS` (new) with the 14 entries in the heredoc's sorted order.
4. Define `_usage` (new) printing `usage: llmctl <module> [args...]` and one `  <name>` line per sorted name to stdout.
5. Define `_check_imports` (new) importing each module of `COMMANDS` in order, printing the count line, and returning 0; an import error propagates, as in the heredoc.
6. Define `main` per Design decisions; for a restricted entry import the module, then call `ConfigLoader.restrict_to(config)`, then call the function.
7. Define `import_targets` (new).

### Method
- Import `ConfigLoader` inside the handler path, as in the heredoc's _restrict helper.
- Return the handler's value unchanged, and 0 for `None`, as the heredoc does. Every one of the 14 handlers is annotated `-> int` or `-> None` (`rg "^def (main|cli_main)"` on the 14 modules, checked in Step 3a), so the return type is `int`.

### Details
- Messages and exit codes are byte-identical to the heredoc, because `deploy/init_db.sh` and `deploy/setup_services.sh` read them.

### Companion test files
- `tests/entrypoints/test_entrypoints_llmctl.py` (new)
  - Procedure: parse `COMMANDS` and `_IMPORTS` and each _restrict(...) call from the LAUNCHER_PY heredoc of `deploy/build_llmctl_binary.sh` and assert equality with `COMMANDS` (names, function, config); test no argument (2, usage), `--list`/`-h`/`--help` (0, sorted names), `--check-imports` with `importlib.import_module` replaced (count line, 0), an unknown module (2, stderr text), a handler returning `None` (0), a handler returning 3 (3), `sys.argv` passed as `[module, *rest]`, and the restricted order import, restrict, call, with recorders via `monkeypatch`.
  - Validation: `uv run pytest tests/entrypoints/test_entrypoints_llmctl.py -q`.

## Compatibility considerations
- The command line, output, and exit codes stay those of today's `llmctl` binary, so the callers in `deploy/` need no change when binmod004 switches to the dispatcher.

## Security considerations
- The restricted entries keep their config restriction before the handler runs.

## Rollback considerations
N/A: revert the commit; nothing imports the module before binmod002.

## Validation plan
- `uv run pytest tests/entrypoints/test_entrypoints_llmctl.py -q`, ruff, and mypy as in `rules/toolchain.md`.

## Completion criteria
- `COMMANDS` equals the heredoc table, and every heredoc branch has a passing test.

## Out of Scope
- Changing the `llmctl` command set.

- The onefile build scripts (`deploy/build_binaries.sh`, `deploy/build_eventbus_binary.sh`, `deploy/build_llmctl_binary.sh`), `deploy/deploy.sh`, the service scripts, and anything under `/opt/llm` stay unchanged (Plan Scope).
- The launcher stub, the runtime venv, artifact placement, and freshness of the deployed set belong to binmod002 and binmod003.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write `CommandEntry` (new), `COMMANDS`, `main`, and `import_targets` | Completed | 20261226-171136 | 20261226-171136 |  |
| 2 | Write the companion tests in `tests/entrypoints/test_entrypoints_llmctl.py` | Completed | 20261226-171136 | 20261226-171136 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-171136 | 20261226-171136 |  |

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
- **Requirement ID**: `REQ-001` (same behavior per program name)
- **Source issue**: issues/20261226-134900_binmod001_build-extension-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-141259_binmod001_build-extension-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-150619
- **Related target files**: `scripts/entrypoints/llmctl.py`, `tests/entrypoints/test_entrypoints_llmctl.py`
