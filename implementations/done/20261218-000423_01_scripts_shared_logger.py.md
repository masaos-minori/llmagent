## Goal

Add one log-path builder `server_log_path` (new) to `scripts/shared/logger.py`, wrapping the private `_PRODUCTION_LOG_PREFIX`, so the eleven MCP call-site literals (procedures 02-13) resolve through one definition with byte-identical paths (Plan `REQ-001` single builder, `REQ-002` literal removal).

## Scope
**Release unit**: helper + fifteen production edits + three tests + two docs

- Plan steps cited: 1 (shared helper + helper tests). The helper tests are procedure 14; the call-site rewires are procedures 02-13.

## Assumptions

- The helper composes the path only: the `LLMAGENT_LOG_DIR` redirect stays in `Logger`/`_apply_log_dir_override` (plan Design decision 1; `conftest.py:204` import-time contract and the `tests/test_production_isolation.py` guard layer keep working unchanged).
- `_PRODUCTION_LOG_PREFIX` ends in `/` (verified plan Background `:49`), so `f"{_PRODUCTION_LOG_PREFIX}{name}.log"` reproduces every hand-typed literal exactly; no call site imports the prefix (plan REQ-001 privacy clause).
- `AGENT_LOG_PATH` (public production-path constant, verified `:52`) is the precedent this helper parametrizes; it stays untouched (plan Background bullet 2).

## Design decisions

- Public function, private prefix: the module exposes the directory through behavior instead of exporting the constant — eleven modules stop typing it while the string keeps one owner (plan Design decision 1).
- No redirect logic and no validator inside the helper (plan Design decision 4, Assumptions 5): `validate_server_key()`'s underscore-key regex would reject the hyphenated stems, and the plan forbids both the validator and a resolver relocation.

## Alternatives considered

- A per-server constant like `SHELL_LOG_PATH = "/opt/llm/logs/shell-mcp.log"` mirroring `AGENT_LOG_PATH` — rejected: ten different filenames share one rule, so a function is the parametrized sibling (plan Historical analysis).
- Folding the builder into `scripts/shared/runtime_paths.py` — rejected per plan Out-of-Scope bullet 3 (runtime_paths owns config/registry/repo resolvers, not log names) and Assumptions 2.

## Implementation
### Target file
`scripts/shared/logger.py`

### Procedure
1. Insert the new function between the `AGENT_LOG_PATH` constant block (ends `:53`) and `def _apply_log_dir_override` (`:55`), keeping one blank-line separation consistent with the module's existing layout.
2. Do not touch `LOG_DIR_ENV`, `_PRODUCTION_LOG_PREFIX`, `AGENT_LOG_PATH`, `_apply_log_dir_override`, or any `Logger` semantics (plan REQ-001 unchanged list).

### Method
```python
def server_log_path(name: str) -> str:
    """Build the production log path for a server log stem.

    name is the server's log stem (for example "shell-mcp"). The LLMAGENT_LOG_DIR
    redirect stays in Logger via _apply_log_dir_override; this function only
    composes the production path from the module-private prefix.
    """
    return f"{_PRODUCTION_LOG_PREFIX}{name}.log"
```

### Details

- The module docstring (which carries the `tools/check_docstrings_baseline.txt` row `shared/logger.py` `missing separator`) is not edited — the baseline row survives trivially (plan REQ-005).
- Module size 7662 B plus this addition stays far under the 32768 B gate (plan Background bullet 6).
- The function is typed `-> str`; call sites pass module-scope `str` constants, so mypy checks the name-to-path flow at every call boundary (plan Validation quality analysis).

## Compatibility considerations

- No existing import or call of `logger.py` changes; the helper is additive, so Phase 1 lands green on its own (plan Release units Reason: "the helper compiles alone").

## Security considerations

N/A: string composition from a module-private constant and a caller-supplied stem; no filesystem access, auth, or config read (plan Security design — validator explicitly out of scope).

## Rollback considerations

N/A: revert the commit (single-commit release unit).

## Validation plan

- Contract pins (procedure 14's tests, run after this edit): `uv run pytest tests/shared/test_logger.py` green at 38 (snapshot 36 before the edit per plan Tests order).
- Greps: `rg -n "def server_log_path" scripts/shared/logger.py` reports one definition; `rg -n "_PRODUCTION_LOG_PREFIX" scripts/mcp_servers` empty (plan AC-1, batch-checked after procedure 13).
- Static gates (batch mode, after the final release-unit member): `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` Success, `uv run ruff check scripts` clean, `uv run python tools/check_module_size.py` ALL OK, `uv run python tools/check_docstrings.py` no new finding.

## Completion criteria

- `scripts/shared/logger.py` exports exactly one `server_log_path` (new) building `f"{_PRODUCTION_LOG_PREFIX}{name}.log"`, and nothing else in the module changed.
- The helper's literal output is pinned by procedure 14's production-literal test, and its redirect interaction by procedure 14's helper-built-path test (plan REQ-006).
- Static gates clean with no new suppression (plan AC-4).

## Out of Scope

- The call-site rewires in the eleven log-writing modules (procedures 02-13).
- The helper tests in `tests/shared/test_logger.py` (procedure 14) and the table test (procedure 15).
- Applying the helper to the 13 `scripts/rag` and 6 `scripts/agent` literals (plan Out-of-Scope bullet 1, UNK-02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-003542 | 20261218-004421 | Plan step 1 Files: scripts/shared/logger.py |
| 2 | Add or update tests per Validation plan (tests live in procedure 14) | Completed | — | 20261218-004421 | N/A: no test change in this cycle (tests live in procedure 14); targeted full-scope run 19908 passed / 1 unrelated eventbus auth flake (standalone rerun 2/2 pass) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-004421 | 20261218-075436 | Batch mode: full-suite gates run once after procedure 15 Step 3e gates Pass (gates fast, mypy, bandit, lint-imports 10 kept); full-suite row closes at end-of-unit run end-of-unit: full suite 19915 passed / 1 skipped / 0 failed; coverage xml + diff-cover 92% >= 90 Pass; run_validation_gates.py --full all Pass (mypy 720 files, ruff, lint-imports 10 kept, bandit -ll, taxonomy, pre-commit, reference-drift, cited-adr-tests); 3 baseline diffs empty |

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
- **Requirement ID**: `REQ-001` (one builder, prefix private, redirect unchanged), `REQ-002` (byte-identical paths via the helper)
- **Source issue**: `issues/20261214-174015_mcpsrvrev015_centralize-server-log-paths.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-091541_mcpsrvrev015_centralize-server-log-paths.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-000423
- **Related target files**: `scripts/shared/logger.py`
