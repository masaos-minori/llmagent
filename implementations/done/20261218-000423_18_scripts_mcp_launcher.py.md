## Goal

Make the AST launch registry of `scripts/mcp_launcher.py` see the ten `server_name = SERVER_NAME` class attributes introduced by procedures 02-13: resolve a Name-valued `server_name` class attribute through same-file module constants and `mcp_servers.*` import bindings, with three synthetic-fixture tests in `tests/mcp_servers/test_mcp_launcher.py` (Plan `REQ-003` constant swaps, `REQ-008` zero behavior change; Plan Amendment 1).

## Scope
**Release unit**: helper + fifteen production edits + three tests + two docs

- Plan steps cited: 2 (rewire eleven call sites). The swaps are procedures 02-13; this procedure keeps the launch registry intact across them (Plan Amendment 1 adds the launcher scan edit and three fixture tests to this release unit).

## Assumptions

- Anchors re-derived by token at execution HEAD `ed546f6bf`: `_literal_class_attrs` (`:44`), `discover_server_metadata` (`:68`), the server_name gate `name = attrs.get("server_name")` / `if not isinstance(name, str):` / `continue` (`:86-88`), module constants `_SCRIPTS_DIR :29` / `_SERVERS_DIR :30`; test file: `test_static_scan_finds_the_ten_servers` and `_EXPECTED_KEYS` verified green before the swaps.
- The conflict is plan-invisible by design: the Background verified `server_name` appears once in `scripts/mcp_launcher.py` but not the `ast.literal_eval` mechanism; the first two swaps (procedures 02-03) dropped `shell` and `mdq` from the registry and failed `test_static_scan_finds_the_ten_servers` and `test_launch_restricts_config_before_importing_only_the_chosen_module`. Owner decision 2026-12-18: extend the scan rather than keep the class-attribute literals.

## Design decisions

- Resolution applies only to `server_name`; `server_key`, `own_config_file`, and `http_port` stay literal-only in `_literal_class_attrs`, so registry keys derived by the `removesuffix("-mcp")` fallback (`web-search`, `rag-pipeline`) keep today's values (Plan Amendment 1 decision bullet).
- The follow stays pure AST: same-file module constants and `from mcp_servers... import NAME [as alias]` bindings only, resolved against `_SCRIPTS_DIR`; nothing is imported, no module-level side effect runs (the scan's existing docstring contract). Cross-file resolution is required because `web_search_server.py` binds `SERVER_NAME = WEB_SEARCH_SERVER_NAME` imported from `web_search_models.py` (Plan `REQ-003`).
- A cycle guard on (module path, name) pairs bounds iterative follow; an unresolvable Name yields `None` and the module is skipped exactly as today.

## Alternatives considered

- Keep `server_name = "<literal>"` class attributes and use the constant only in the `Logger` call — rejected by the owner on 2026-12-18: it halves Plan `REQ-003` (one constant per module reused by both consumers).

## Implementation
### Target file
`scripts/mcp_launcher.py`

### Companion test files
- `tests/mcp_servers/test_mcp_launcher.py`

### Procedure
1. In `scripts/mcp_launcher.py`, add `_module_bindings` (new) after `_literal_class_attrs`: return the module-level `NAME = <Constant or Name>` and `NAME: <type> = <Constant or Name>` assignments and the `from mcp_servers.* import ...` bindings of a parsed module (annotated assignments matter: the real constants, such as `WEB_SEARCH_SERVER_NAME`, are annotated).
2. Add `_resolve_server_name_literal` (new): from a ClassDef, find `server_name = <Name>`, then follow (path, name) pairs through constants and import bindings with a seen-set; return the first reachable string Constant value, else None.
3. In `discover_server_metadata`, create one parse cache per call and, when `attrs.get("server_name")` is not a str, try `_resolve_server_name_literal(node, path, cache)` before the `continue` skip.
4. In `tests/mcp_servers/test_mcp_launcher.py`, add after `test_static_scan_finds_the_ten_servers`: a `_scan_synthetic_servers` (new) helper writing synthetic files into `tmp_path` and monkeypatching `_SCRIPTS_DIR`/`_SERVERS_DIR`, then three tests: same-file constant resolved, imported-alias chain resolved (mirrors `web_search`), unresolvable Name still skipped.

### Method
```python
def _module_bindings(tree: ast.Module) -> tuple[dict[str, ast.expr], dict[str, tuple[str, str]]]:
    """Return the module-level constant values and mcp_servers import bindings."""
    constants: dict[str, ast.expr] = {}
    imports: dict[str, tuple[str, str]] = {}
    for stmt in tree.body:
        if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
            if stmt.value is not None and isinstance(stmt.value, (ast.Constant, ast.Name)):
                constants[stmt.target.id] = stmt.value
        elif (
            isinstance(stmt, ast.Assign)
            and len(stmt.targets) == 1
            and isinstance(stmt.targets[0], ast.Name)
            and isinstance(stmt.value, (ast.Constant, ast.Name))
        ):
            constants[stmt.targets[0].id] = stmt.value
        elif isinstance(stmt, ast.ImportFrom) and stmt.module and stmt.module.startswith("mcp_servers"):
            for alias in stmt.names:
                if alias.name != "*":
                    imports[alias.asname or alias.name] = (stmt.module, alias.name)
    return constants, imports
```

```python
        attrs = _literal_class_attrs(node)
        name = attrs.get("server_name")
        if not isinstance(name, str):
            name = _resolve_server_name_literal(node, path, cache)
        if not isinstance(name, str):
            continue
```

### Details

- `_resolve_server_name_literal` (new) uses an explicit stack of (module path, name) pairs: a module-local constant yields its string Constant, a Name constant pushes the next pair in the same module, an import binding maps the dotted module through `_SCRIPTS_DIR.joinpath(*module.split(".")).with_suffix(".py")` and pushes it only when the file exists; parsed bindings are cached per path (None on parse failure). Only `mcp_servers.*` imports are bound, so the follow cannot escape the scanned tree.
- The synthetic fixtures need no real imports: `_is_mcp_server_subclass` reads only the base Name `MCPServer`, and nothing is imported, so fixture class bodies parse without the package being installed.
- The tests mirror the web_search chain: models file defines `WEB_SEARCH_SERVER_NAME = "alias-mcp"`, server file imports it, aliases `SERVER_NAME = WEB_SEARCH_SERVER_NAME`, and the class binds `server_name = SERVER_NAME`; the registry key stays the `removesuffix("-mcp")` fallback value `alias`.

## Compatibility considerations

- Registry content is unchanged for the ten production modules: names, keys, modules, class names, config files, and ports resolve to the same values as today's literals (pinned by the existing `test_static_scan_finds_the_ten_servers` and the new fixture tests); the CLI, `--list`, and launch order are untouched.
- The launcher tests gain three cases; `tests/mcp_servers` collected count rises 4794 -> 4798 (Plan Amendment 1, REQ-008).

## Security considerations

- Resolution is bounded to `mcp_servers.*` bindings and a seen-set; no import, no eval, no filesystem read outside the scripts tree (bandit gate in Validation plan).

## Rollback considerations

- N/A: revert the commit (single-commit release unit; the revert restores the literal-valued registry).

## Validation plan

- After the edit: `uv run pytest tests/mcp_servers/test_mcp_launcher.py -q` green (5 existing + 3 new); `rg -n "def _module_bindings|def _resolve_server_name_literal" scripts/mcp_launcher.py` reports both definitions (Amendment 1 grep gate).
- Batch gates after the final release-unit member (procedure 15): `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run ruff check scripts`, `PYTHONPATH=scripts uv run lint-imports` 10 kept / 0 broken, `uv run python tools/check_docstrings.py`, `uv run python tools/check_module_size.py` (151-line module stays well under the 32768 B gate).

## Completion criteria

- `discover_server_metadata` returns all ten keys with unchanged ServerMeta values while ten modules carry Name-valued `server_name` attributes (procedures 02-13), and the three fixture tests pass.
- Static gates clean with no new suppression.

## Out of Scope

- Resolution of Name values for `server_key`, `own_config_file`, or `http_port` (design decision 1).
- Changes to launch order, CLI keys, or `config/` names (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the launcher resolution and three tests per Procedure/Method/Details | Completed | 20261218-065841 | 20261218-071854 | Plan step 2 (Amendment 1) Files: scripts/mcp_launcher.py, tests/mcp_servers/test_mcp_launcher.py; executed ahead of seq 18: members 02-13 registry discovery depends on it Files: scripts/mcp_launcher.py, tests/mcp_servers/test_mcp_launcher.py; executed ahead of seq 18 (members 02-13 registry discovery depends on it) launcher resolution + 3 tests + companion section implemented; ruff format applied CORRECTION during member 11: real constants are annotated assignments (WEB_SEARCH_SERVER_NAME: str = ...); _module_bindings now also reads ast.AnnAssign and the alias-chain fixture uses an annotated constant; discovered by test_static_scan_finds_the_ten_servers failing on missing 'web-search'; Method block in this document updated to match |
| 2 | Run this file's grep and test gates per Validation plan | Completed | — | 20261218-071854 | grep gates Pass (both defs); tests/mcp_servers/test_mcp_launcher.py 8 passed; escalated targeted full suite 19912 passed / 0 failed (members 02/03 registry restored) post-correction: test_mcp_launcher 8 + production_isolation 24 = 32 passed; web_search 403 passed |
| 3 | Static gates covered by the batch run after procedure 15 | Completed | 20261218-070559 | 20261218-075436 | Batch mode: single full-suite run at end of the release unit gates fast, ruff/mypy/bandit Pass, lint-imports 10 kept; closes at end-of-unit run end-of-unit: full suite 19915 passed / 1 skipped / 0 failed; coverage xml + diff-cover 92% >= 90 Pass; run_validation_gates.py --full all Pass (mypy 720 files, ruff, lint-imports 10 kept, bandit -ll, taxonomy, pre-commit, reference-drift, cited-adr-tests); 3 baseline diffs empty |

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
- **Requirement ID**: REQ-003, REQ-006, REQ-008
- **Source issue**: `issues/20261214-174015_mcpsrvrev015_centralize-server-log-paths.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-091541_mcpsrvrev015_centralize-server-log-paths.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure (Plan Amendment 1, added 2026-12-18 during code-implementation)
- **Generated at**: 20261218-000423
- **Related target files**: `scripts/mcp_launcher.py`, `tests/mcp_servers/test_mcp_launcher.py`
