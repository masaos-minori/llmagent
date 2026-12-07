## Goal
Provide the shell's policy-only redaction module: the values that enter an audit record are produced here, so raw command text, raw argument values, and an absolute working directory never reach `build_event()` (REQ-003, REQ-004, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

One new module inside the shell layer. No I/O, no configuration reads, no record shape, no logging.

## Assumptions
- The shared helpers are `hash_query_value()` (`scripts/mcp_servers/audit.py:82`, first 16 hex of the SHA-256 of a trimmed, lowercased value) and `path_identifier()` (`scripts/mcp_servers/audit.py:127`, root-relative identifier inside an authorized root, the same 16 hex characters otherwise). Both are read, not modified: `scripts/mcp_servers/audit.py` has 16 importing modules, so the plan keeps it out of this Plan's rows.
- `carry_value()` hashes only path-shaped or URL-shaped strings (`scripts/audit_store/events.py:291-320`), so an argument list would enter `details_json` as canonical JSON text. The caller must hash the list itself, which is why the module exposes the hashed list (plan Risk).
- The detail key names `cmd`, `argv`, `cwd` are retained and only their values change (owner decision recorded in plan Assumptions); the keys stay inside `DETAILS_ALLOW_LIST["mcp_tool_exec"]` (`scripts/audit_store/events.py:156-158`).
- `scripts/mcp_servers/shell/shell_server.py` is in the coverage omit list (`pyproject.toml:166`), so the rule that can be tested must live in a measured module and the handler stays a thin caller.
- The module takes the values it needs as arguments, including the allow-listed executable names, so it reads no configuration and no policy object (plan Implementation steps, step 2).
- Import direction: the module imports `scripts/mcp_servers/audit.py`, which is the same layer, so `audit_store gains no import of mcp_servers` and `mcp_servers must not import from agent` both stay kept contracts.

## Design decisions
- The module returns strings only: each function produces the value that will be stored, and no function decides the record shape, the outcome, or the code. That keeps the redaction rule testable without a client, a database, or an HTTP request.
- Command identity is the base name of the first argument, the same base-name rule the authorization path already uses (`scripts/mcp_servers/shell/shell_service.py:341`), and the allow-list membership is decided by the caller, because membership needs the configuration the module must not read.
- The hashed list is canonical JSON text hashed by `hash_query_value()`, not the JSON text itself: AC-1 requires that no raw argument value appears in the record.
- Values that are already identifiers pass through unchanged, so the module does not hash a hash.

## Alternatives considered
- Hash in the handler with `carry_value()`: rejected, because `carry_value()` hashes only path-shaped or URL-shaped strings, so a list value would be stored as JSON text (AC-2 would fail), and the handler is excluded from coverage.
- Return a record dictionary: rejected, because the record shape belongs to `build_event()` and the plan keeps this module free of any record shape (REQ-005, step 2).
- Read the executable allow-list inside the module: rejected, because a policy-only module that reads configuration cannot be tested without the config layer, and the plan keeps configuration reads in the policy layer.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_audit_details.py` (new)
### Procedure
1. Create the module with the shell policy-module docstring shape: policy only, no I/O, no configuration reads, no record shape, and the dependency direction on `scripts/mcp_servers/audit.py`.
2. Add `hash_command(command)` (new): the value for the `cmd` key, produced by `hash_query_value()` on the command string (REQ-003).
3. Add `hash_arguments(argv)` (new): the value for the `argv` key, produced by `hash_query_value()` on the canonical JSON text of the list, so no raw argument value can enter `details_json` (REQ-003, AC-2).
4. Add `cwd_identifier(cwd, roots)` (new): the value for the `cwd` key, `path_identifier()` inside an authorized root and the 16 hex characters otherwise; an empty or missing working directory yields the same empty-value rule the shared helper applies (REQ-003, AC-1).
5. Add `command_identity(argv, allowlist)` (new): the base name of the first argument when it is an allow-listed executable, otherwise `hash_query_value()` on that base name, so the value is never raw command text (REQ-004, AC-3).
6. Keep the module free of configuration reads and of any record shape: every value it needs arrives as an argument, and the handler composes the record (REQ-003, REQ-005, step 2).

### Method
New policy-only module: four pure functions, one per value the record carries, each calling an existing shared helper.

### Details
- The module does not import `build_event()`, `append_event()`, or the client: it produces values, and the call boundary assembles the event.
- Detail key names stay the strings the allow-list already registers, so the module returns values under the names the handler passes to `build_event()`.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: Plan row 5 creates `tests/mcp_servers/shell/test_shell_audit_emission.py` (new) and carries its own document, so this row writes no test.

## Compatibility considerations
- `tests/mcp_servers/test_audit_redaction.py` covers the shared redaction and exactly-once rules and must keep passing unchanged (REQ-001, REQ-003); this module adds a shell caller of the same helpers, not a new rule.
- `tests/shared/protocols/test_shell_policy.py` and `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` pin the retained `audit_log_path` field; neither reads this module, so both must keep passing (REQ-012).
- The module is measured, so `uv run diff-cover` reads its coverage; the handler stays coverage-omitted (plan Risk).

## Security considerations
- This module is the source-side control that keeps secrets out of the persisted record: command text, argument values, absolute paths, environment values, and secrets are hashed before they can enter `details_json` (REQ-003, AC-1, AC-2).
- The record stays below `MAX_EVENT_BYTES` because every value is a fixed-length hash or a root-relative identifier (AC-12).

## Rollback considerations
N/A: delete the new module; plan row 3 is its only caller, so the rollback is the emission unit.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_audit_details.py`, `uv run mypy scripts/mcp_servers/shell/shell_audit_details.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_audit_emission.py -q` (every returned value is a hash or a root-relative identifier).
- `uv run lint-imports` for the new module (10 kept contracts, 0 broken).
- `uv run bandit -r scripts/mcp_servers/shell/ -c pyproject.toml`, `uv run radon cc scripts/mcp_servers/shell/shell_audit_details.py -s` (every block grade A).
- `uv run python tools/check_docstrings.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Every value the module returns is a 16-hex hash or a root-relative identifier, the allow-listed identity is never raw command text, and no configuration or record shape appears in the module (REQ-003, REQ-004, REQ-005, AC-1, AC-2, AC-3).

## Out of Scope
- The emission itself and the response shape (plan row 3).
- The removal of the second writer (plan row 4).
- The shared helpers and the exactly-once guard, which this Plan does not modify.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | New module; row 3 is its only caller. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Row 5 has its own procedure document. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Coverage gate reads this module, not the coverage-omitted handler. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is plan rows 10 and 11. |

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
- **Requirement ID**: REQ-003, REQ-004, REQ-005
- **Source issue**: `issues/20261202-145117_shellmcp003_shell-audit-writer-events.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-091718_shellmcp003_shell-audit-writer-events.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-174147
- **Related target files**: `scripts/mcp_servers/shell/shell_audit_details.py`
