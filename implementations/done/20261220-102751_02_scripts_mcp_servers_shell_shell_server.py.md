## Goal

Declare the shell server's catalog capability identifier as a module constant and pass it to the health producer, so a healthy shell body publishes `shell.execution` and the Agent's startup proof can succeed (REQ-002: the handler declares the name and computes no second state).

## Scope
**Release unit**: producer-fix

- In scope: one module constant and one added argument in the `/health` handler of `scripts/mcp_servers/shell/shell_server.py`.
- Out of scope: the producer parameter itself (plan row 1), the prerequisite map and counts builders, the tool-dispatch path, and the timeout reason (row 3).

## Assumptions

- `declared_capabilities` exists after plan row 1 lands (its document marks it new); this row passes it, it does not define it.
- Plan Decision D1: publishing the catalog name from the server is the fix; no Agent-side prerequisite-derivation rule.

## Design decisions

- Add `SHELL_CAPABILITY` (new) = `"shell.execution"` as a module-level constant following the mdq pattern: `MDQ_CAPABILITY` at `scripts/mcp_servers/mdq/health_check.py:54`, whose comment states the constant is the name the catalog names so the reported state is the read name.
- The `/health` handler adds `declared_capabilities=(SHELL_CAPABILITY,)` to the existing `make_health_response` call (`scripts/mcp_servers/shell/shell_server.py:286-294`) and computes no state of its own: the prerequisite entries, counts, security block, and audit-availability field come from the unchanged arguments (REQ-002).

## Alternatives considered

- Inline the literal `"shell.execution"` at the call site: rejected — the catalog pairing must read as a named constant, which is also the pairing the row-7 agreement test locates.
- Compute the capability state in the handler from the `_shell_prerequisites` results like github's `_github_capabilities`: rejected — shell's state is already the prerequisites aggregate the producer derives; a handler-side computation would be the second state the Issue forbids.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_server.py`
### Procedure
Add `SHELL_CAPABILITY` (new) near the module-level constants after the imports (`from mcp_servers.health_response import dedup_health_details, make_health_response` at `scripts/mcp_servers/shell/shell_server.py:53`), with a short comment naming `config/tool_catalog.toml` as the source of the identifier; add the `declared_capabilities=(SHELL_CAPABILITY,)` argument to the `/health` call (line 286 region).
### Method
Two localized edits; no signature or control-flow change elsewhere in the module.
### Details
- The catalog declares `capabilities = ["shell.execution"]` and `required_capability = "shell.execution"` (`config/tool_catalog.toml:108-111`); the constant must match byte-for-byte.
- Module size 19135 B against the 32768 B ceiling (headroom 13633 B): no baseline row moves.

### Companion test files
- `tests/mcp_servers/shell/test_shell_health_posture.py`
  - Procedure: extend the pinned published-key-set assertions `test_published_check_ids_cover_shell_s_own_rules` (line 136) and `test_a_ready_body_carries_no_prerequisite_code` (line 321) to include `shell.execution` while keeping each assertion's original intent; add regression cases: a ready body carries `shell.execution` `ok` beside the prerequisite entries, and a refused prerequisite yields a non-`ok` state for the name (Plan AC-3).
  - Validation: `uv run pytest tests/mcp_servers/shell/`; run the suite before editing any assertion and update every pinned-set assertion the failure list reveals (Plan UNK-03) in the same commit.

## Compatibility considerations

- With plan row 1 landed, the shell body gains the entry and `readiness_from_report(..., "shell.execution").proven("shell.execution")` returns True for a ready server (AC-1); the posture gate and status display gain one vocabulary-checked entry they already tolerate.
- Shell-suite assertions that pin the exact published-key set move in this same commit — landing row 1 alone leaves them green, landing this row without the assertion updates does not.

## Security considerations

- The constant is a literal matching the catalog; no new input surface, and the published entry carries only a vocabulary state and reason code (no token, path, or command data).

## Rollback considerations

- Revert the commit (constant plus argument plus companion test updates revert together): the body returns to prerequisite-only and startup refuses again. No migration involved.

## Validation plan

| Strategy | Command | Expected outcome |
|---|---|---|
| Shape regression | `uv run pytest tests/mcp_servers/shell/` | Ready body carries `shell.execution` `ok`; refused-prerequisite case non-`ok`; suite green after the pinned-set updates |
| Producer pairing | `uv run pytest tests/mcp_servers/test_health_response.py` | Row 1's suite stays green against the real handler shape |
| Gates | `uv run python tools/run_validation_gates.py` | No gate failure |

## Completion criteria

- The shell `/health` payload contains `shell.execution` with the derivation's state next to the unchanged prerequisite entries and counts (AC-1's payload half), and the shell suite passes in the same commit as the constant, with each updated assertion keeping its original intent.

## Out of Scope

- The producer parameter (row 1), the timeout reason (row 3), the four-reader agreement extension (row 6), the catalog agreement test (row 7), and the documentation rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-20 | 2026-12-20 | Files: `scripts/mcp_servers/shell/shell_server.py`, `tests/mcp_servers/shell/test_shell_health_posture.py` |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-20 | 2026-12-20 | Suite run first: pinned-set failure list revealed only `test_a_ready_body_carries_no_prerequisite_code` (UNK-03); updated it plus added 2 regression cases; `test_published_check_ids_cover_shell_s_own_rules` stayed green unmodified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-20 | 2026-12-20 | Release unit `producer-fix`: unit full suite Pass (rc=0) and diff-cover Pass after row 6. Targeted `tests/mcp_servers/shell/` + `tests/mcp_servers/test_health_response.py` green (411); mypy Success; fast gates Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | 2026-12-20 | No docs row belongs to this document |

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
- **Requirement ID**: REQ-002 (declare the catalog identifier and pass it from the handler)
- **Source issue**: issues/20261220-094043_mcpready001_shell-readiness-capability-proof.md (archived under issues/done/ 2026-12-20)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-101846_mcpready001_shell-readiness-capability-proof.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-102751
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`, `tests/mcp_servers/shell/test_shell_health_posture.py`
