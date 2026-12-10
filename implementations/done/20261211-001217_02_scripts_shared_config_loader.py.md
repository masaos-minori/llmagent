## Goal

Make `scripts/shared/config_loader.py` authorize a config name and resolve that same name through one normalization rule, so the permission check and the file a read reaches cannot diverge (REQ-002), and state the enforcement rule and its recorded exception in the module (REQ-001, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `_check_permission`, `_resolve_path`, `restrict_to`, and the module docstring of `scripts/shared/config_loader.py`.
- Out of scope: `scripts/eventbus/config.py` (the documented exception is stated here, not changed), `ConfigPermissionError` and the other error classes in `scripts/shared/config_errors.py`, and any ADR.

## Assumptions

- The allowed-file set is declared with config extensions (`_BASE_CONFIG_FILES` at `scripts/shared/config_loader.py:28` is `("agent.toml",)`), so normalization to a basename with a declared extension matches how every production caller restricts itself.
- Existing basename pins in `tests/shared/test_config_loader.py:141` and `:153` stay passing: the normalization only adds a declared extension when none is present, so a name such as `a.toml.bak` still fails.
- `scripts/mcp_servers/server.py` and `scripts/mcp_launcher.py` are the entry points that call `restrict_to()`; neither supplies a directory component today.

## Design decisions

- One private static helper `_normalized_name()` (new) in `scripts/shared/config_loader.py` is the single rule: take the basename, then append `.toml` when the name carries no `.toml` or `.json` suffix. Both the permission check and the path resolution call it (REQ-002).
- The enforcement rule is stated in the module docstring as one sentence, together with the recorded exception: `scripts/eventbus/config.py` loads through `ConfigLoader` with an explicit path and does not call `restrict_to()` (REQ-001, REQ-005). The exception is stated as an exception, not omitted.

## Alternatives considered

- Normalize only inside `_resolve_path` and compare the resolved basename against the allowed set at check time: rejected because the two rules would still be written twice and could diverge again.
- Reject extension-less names outright: rejected because `_resolve_path` deliberately appends `.toml` today (`:163`), and rejecting them would remove a supported call form instead of making authorization agree with it.

## Implementation
### Target file
`scripts/shared/config_loader.py`

### Procedure

- Add the module-level or static helper `_normalized_name()` (new) implementing the single normalization rule.
- Replace `basename = Path(name).name` in `_check_permission` at `scripts/shared/config_loader.py:120` with the helper's result, keeping the refusal message shape (`:122-125`).
- Replace the body of `_resolve_path` at `:161-164` so it composes `self._config_dir / Path(_normalized_name(name))` instead of computing the extension locally.
- Normalize each declared filename through the same helper when `restrict_to` builds `new_set` at `:52`.
- State the boundary rule and the EventBus exception in the module docstring at `:1-6`.

### Method

- `_normalized_name()` signature: `def _normalized_name(name: str) -> str:` returning `Path(name).name` unchanged when it ends with `.toml` or `.json`, otherwise that basename plus `.toml`.
- Keep `_validate_names` (`:128-137`) unchanged: it still rejects non-string and blank names before normalization runs, so the helper only receives validated strings.
- Keep the `load_all()` permission check (`:99`) calling `_check_permission(_BASE_CONFIG_FILES, "load_all()")` unchanged; the entries are already normalized values.

### Details

- After the change, `load("agent")` in a process restricted to `agent.toml` is authorized and resolves to the same file the check approved; today the check compares the raw basename `agent` and refuses.
- The message text and exception types are unchanged: `ConfigPermissionError` still names the basename and the allowed set, and `ConfigMissingError`, `ConfigParseError` and `ConfigReadError` still come from `_load_single` (`:146-157`).
- Permission behavior for names with a directory component stays basename-based, matching `Path(name).name` in both paths.

## Compatibility considerations

- 53 importers use `ConfigLoader`; the public API (`load`, `load_all`, `restrict_to`, `_reset_for_testing`) is unchanged, so no caller edit is required.
- The change can only widen authorization to a name that already resolves to an authorized file; it never authorizes a file outside the declared set.
- Message text is preserved, so `tests/shared/test_config_loader.py` pins and the entry-point startup paths are unaffected.

## Security considerations

- The boundary is now enforced by construction: the string the permission check compares is the string the read resolves, which removes the divergence `REQ-002` targets.
- The error message keeps naming only the basename and the allowed set, never a configuration value.

## Rollback considerations

- Revert the commit. No configuration file or on-disk state changes; the allowed-file semantics are identical for every name that already carried an extension.

## Validation plan

- `uv run pytest tests/shared/test_config_loader.py` (row `10` adds the directory-component and unexpected-path cases).
- `uv run pytest tests/agent/test_config_permission_cross_server.py tests/mcp_servers/test_config_isolation_import.py` — the consumer groups that pin `restrict_to()` enforcement across processes.
- `uv run ruff format && uv run ruff check && uv run mypy`, then `uv run lint-imports` (`shared-is-leaf` KEPT).

## Completion criteria

- `_check_permission` and `_resolve_path` both obtain their name from `_normalized_name()`, and no other place computes a config basename.
- A restricted process is refused for a file outside its declared set, and is not refused for a name whose normalized form is in that set.
- `tests/shared/test_config_loader.py` passes with the existing basename pins intact.

## Out of Scope

- Changing the EventBus loading path or its exception (Plan Out-of-Scope).
- Adding new configuration keys or a general unknown-key rule for the RAG section (`UNK-03`).
- Redaction or message-shape changes in other shared modules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-030520 | 20261211-030532 |  |
| 2 | Run the paired test procedure `implementations/20261211-001217_10_tests_shared_test_config_loader.py.md` | Completed | 20261211-030520 | 20261211-030532 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-030520 | 20261211-030532 |  |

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
- **Requirement ID**: `REQ-001` (file authorization as one rule), `REQ-002` (one normalization rule), `REQ-005` (recorded EventBus exception)
- **Source issue**: `issues/20261204-102136_shared001_config-isolation-secret-safety.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-143845_shared001_config-isolation-secret-safety.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-001217
- **Related target files**: `scripts/shared/config_loader.py`
