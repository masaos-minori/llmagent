## Goal

Add the unexpected-path and single-normalization-rule cases to `tests/shared/test_config_loader.py` while keeping the existing basename pins (REQ-012; AC-02).

## Scope
**Release unit**: value-free message shape and its assertions

Test-only change in `tests/shared/test_config_loader.py`. Covers `implementations/20261211-001217_02_scripts_shared_config_loader.py.md`.

## Assumptions

- The pins at `tests/shared/test_config_loader.py:141` (directory component allowed by basename) and `:153` (exact basename rejects `a.toml.bak`) stay as they are; the new cases must not weaken them.
- `reset_class_state` at `:31` already clears `ConfigLoader._allowed_files` between tests, and `tmp_cfg` at `:39` builds a loader rooted at `tmp_path`.
- The `Restricted` cases live in `TestRestrictToIsolation` (`:95-165`); new cases go there rather than in a new class.

## Design decisions

- Assert agreement between the two paths instead of asserting a helper's output: each case supplies one name and asserts either acceptance plus the resolved file, or refusal naming the normalized basename.
- Cover the three normalization inputs: an extension-less name, a name with a directory component, and a name that would escape the config directory.

## Alternatives considered

- N/A: test-row document.

## Implementation
### Target file
`tests/shared/test_config_loader.py`

### Procedure

- Add `test_extension_less_name_resolves_to_the_allowed_file` (new): `ConfigLoader.restrict_to("agent.toml")`, write `agent.toml` in `tmp_path`, then `loader.load("agent")` returns its contents.
- Add `test_directory_component_and_bare_name_normalize_identically` (new): with the same restriction, `load("a.toml")` and `load("./sub/a.toml")` both read the same file under `config_dir`.
- Add `test_unexpected_path_outside_the_allowed_set_is_refused` (new): `load("../secrets.toml")` raises `ConfigPermissionError`, and the message names the basename and the allowed set.
- Add `test_restriction_and_resolution_cannot_diverge` (new): for a name the check accepts, assert the loaded file is the file the allowed set declares.

### Method

- Build files with the existing pattern (`(tmp_path / "a.toml").write_text("[section]\nfoo = 1\n")`) and read values from the returned dict.
- Use `pytest.raises(ConfigPermissionError, match=...)` with the basename, not the full path, so the message shape stays pinned.
- Keep `TestExtensionResolution` (`:167-208`) unchanged: those cases pin extension appending on the resolution side.

### Details

- The escape case works because normalization yields `secrets.toml`, which is outside the allowed set; the case pins that no traversal form bypasses the check.
- Import `ConfigPermissionError` from `shared.config_errors`, as the module already does at the top of the test file.

## Compatibility considerations

- Test-only change; the cross-process pins in `tests/agent/test_config_permission_cross_server.py` and `tests/mcp_servers/test_config_isolation_import.py` must stay green, which is the compatibility check for the widened normalization.

## Security considerations

- The refusal case is the `AC-01` evidence that a restricted process is refused for a file outside its set.

## Rollback considerations

- N/A: revert the commit, together with row `02`, whose normalization rule these cases pin.

## Validation plan

- `uv run pytest tests/shared/test_config_loader.py -v`.
- `uv run pytest tests/agent/test_config_permission_cross_server.py tests/mcp_servers/test_config_isolation_import.py`.
- `uv run ruff format && uv run ruff check` on the test module.

## Completion criteria

- A supplied name is either accepted and read from the file the allowed set declares, or refused with the normalized basename in the message.
- The two existing basename pins still pass unchanged, and every new case fails if the permission check and the resolver are normalized differently.

## Out of Scope

- Changes to `scripts/eventbus/config.py` behavior or to `ConfigPermissionError` text.
- Tests for `scripts/shared/tool_catalog.py`, which is row `11`.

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
- **Requirement ID**: `REQ-012` (updated and new tests), `REQ-002` (the rule the cases pin)
- **Source issue**: `issues/20261204-102136_shared001_config-isolation-secret-safety.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-143845_shared001_config-isolation-secret-safety.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-001217
- **Related target files**: `tests/shared/test_config_loader.py`
