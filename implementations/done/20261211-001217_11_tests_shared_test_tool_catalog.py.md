## Goal

Create `tests/shared/test_tool_catalog.py` (new) so the single tool-catalog read path is covered for the first time, including the boundary that the read is data outside `ConfigLoader` authorization (REQ-012; AC-04).

## Scope
**Release unit**: value-free message shape and its assertions

New test module covering `implementations/20261211-001217_03_scripts_shared_tool_catalog.py.md`.

## Assumptions

- Today every catalog read in tests is patched at the call site (`tests/agent/test_mcp_health_posture.py:744`, `tests/agent/services/test_mcp_tool_discovery.py:2549`); no test calls `scripts/shared/tool_catalog.py` itself, which is why this row exists.
- `tests/integration/test_standard_config_integration.py:246-264` already pins the catalog as the single owner of tool facts against the real `config/tool_catalog.toml`; this module tests the reader, not the file contents.
- `ConfigLoader._allowed_files` is process-global class state, so a case that restricts it must restore it through `ConfigLoader._reset_for_testing()` in teardown.

## Design decisions

- Test the reader against a `tmp_path` catalog rather than the shipped `config/tool_catalog.toml`, so shape assertions do not drift with catalog edits.
- Cover the boundary positively and negatively: a restricted process can still read the catalog, and the read never raises `ConfigPermissionError`.

## Alternatives considered

- Extend the existing integration test: rejected because it asserts ownership facts, not the read path or its exception contract, and it depends on the shipped file.

## Implementation
### Target file
`tests/shared/test_tool_catalog.py` (new)

### Procedure

- Add a module-scoped fixture that writes a minimal `[server.<key>]` catalog into `tmp_path` and returns its directory.
- Add `test_load_tool_catalog_returns_parsed_entries` (new): `load_tool_catalog(config_dir=...)` returns the parsed `[server.<key>]` mapping.
- Add `test_filename_constant_is_the_read_path` (new): the reader joins `TOOL_CATALOG_FILENAME` onto the resolved config directory, asserted by writing a differently named file and expecting `OSError`.
- Add `test_invalid_toml_raises_toml_decode_error` (new).
- Add `test_restricted_process_can_still_read_the_catalog` (new): after `ConfigLoader.restrict_to("agent.toml")`, the same read succeeds and no `ConfigPermissionError` is raised; teardown calls `ConfigLoader._reset_for_testing()`.

### Method

- Import from `shared.tool_catalog` (`load_tool_catalog`, `TOOL_CATALOG_FILENAME`) and from `shared.config_loader` (`ConfigLoader`).
- Keep one assertion per case and no patching of the reader itself: patching would reproduce the gap this module removes.

### Details

- The fixture's catalog mirrors the shipped shape: `[server.<key>]` tables with a `required_capability` key, so the case documents the contract the Agent lifecycle reads.
- The missing-file case asserts `OSError`, matching the `Raises:` contract at `scripts/shared/tool_catalog.py:35-37`.

## Compatibility considerations

- New module: no existing consumer or fixture depends on it.
- The `_reset_for_testing()` teardown keeps the global restriction state clean for other test modules in the same session.

## Security considerations

- Pins the one config-directory read that is exempt from `restrict_to()`, so a future change that removes the exemption or extends it is visible in test output.

## Rollback considerations

- N/A: delete the new file by reverting the commit; row `03`'s docstring change is text-only and stays valid either way.

## Validation plan

- `uv run pytest tests/shared/test_tool_catalog.py -v` (run with `git add -N tests/shared/test_tool_catalog.py` first so the validation gates see the new file).
- `uv run python tools/run_validation_gates.py` and `uv run diff-cover` for the new module's coverage.

## Completion criteria

- The reader is exercised directly for the parsed-data, missing-file and invalid-TOML paths.
- A restricted process reads the catalog without `ConfigPermissionError`, and the test restores the global restriction state.

## Out of Scope

- Asserting the contents of `config/tool_catalog.toml`.
- Changing `scripts/shared/tool_catalog.py` behavior or `ConfigLoader` rules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module and add the cases described in Implementation > Procedure | Completed | 20261211-030521 | 20261211-030532 |  |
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
- **Requirement ID**: `REQ-012` (new tests cover the untested catalog read), `REQ-004` (the boundary the cases pin)
- **Source issue**: `issues/20261204-102136_shared001_config-isolation-secret-safety.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-143845_shared001_config-isolation-secret-safety.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-001217
- **Related target files**: `tests/shared/test_tool_catalog.py`
