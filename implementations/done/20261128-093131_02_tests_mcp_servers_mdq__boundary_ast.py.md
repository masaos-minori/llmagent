## Goal

Provide the AST decisions the boundary test needs — alias-aware import resolution, connection-creation call sites, and the exception record shape — so the test decides from the parsed tree instead of from text (`REQ-002`, `REQ-003`, `AC-2`).

## Scope
**Release unit**: N/A: not part of a release unit

- New helper module with three responsibilities: resolve imported packages per module, report the call sites that create a SQLite connection, and define the exception record shape the boundary test uses.
- No test cases in this module: the cases live in `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` (row 3), which is the module `rules/toolchain.md:169` and `tools/_validation_gate_toolchain.py:117` run.

## Assumptions

- The helper is imported as `tests.mcp_servers.mdq._boundary_ast`. `tests/__init__.py` exists and `tests/mcp_servers/mdq/` has no `__init__.py`, so the subpackage resolves as a namespace package, the same way `tests.shared.runtime_tool_factory` and `tests.agent._producer_registry` are imported today.
- Module classification stays as it is: `tools/check_test_taxonomy.py` classifies only `tests/agent` and `tests/shared`; a module outside those areas is checked only when it carries a marker, and a helper module carries none.
- The helper must keep the boundary test's recorded profile: `radon cc -s` rank A for every function, no `vulture` finding at `--min-confidence 80`, no `bandit -c pyproject.toml -ll` finding (Plan Step 5 baseline).
- The AST pattern to follow is `tests/rag/test_maintenance_boundaries.py:13-23`, which resolves imports but not calls; this module adds the call resolution.
- Comment and docstring text cannot produce a violation because the decision is taken from parsed nodes, which is the difference `REQ-002` asks for.
- Dynamic access through `importlib` or `getattr` is not detected (`UNK-04`, plan default: static aliases only), and the documentation states that limit in row 4.
- Verified at current HEAD: `ruff` and `mypy` in the full sequence cover `scripts/`, `tests/eventbus`, `tools` (`pyproject.toml` `[tool.mypy] files`), so this helper is not type-checked by the full sequence; the targeted `uv run mypy` command in the Validation plan is what checks it.
- Verified at current HEAD: the `shared` modules with a real connection call are `scripts/shared/schema_fingerprint.py:274` (in-memory) and `scripts/shared/mcp_dedup.py` (`scripts/shared/mcp_dedup.py:172`, `:418`, `:489`), and they are the only two `shared` modules containing the literal `sqlite3.connect` pattern, so the AST decision names the same two modules the substring scan named and both need an exception record. The comment occurrences at `scripts/shared/mcp_dedup.py:25` and `scripts/shared/mcp_dedup.py:168` are not counted by the AST decision. Four other `shared` modules import `sqlite3` (`mcp_dedup_claim.py`, `mcp_dedup_ledger.py`, `execution_snapshot.py`, `mcp_dedup_rows.py`) and match none of the three patterns; an `import sqlite3` is not itself a violation, so no record is needed for them.
- Plan Step 5 baseline applies to this helper (`radon cc -s` rank A for every function). Measured on the helper as written: `connection_call_sites` reports C (16), `_static_target` B (7), `resolve_imports` B (6), so the baseline holds only when binding resolution and call classification are split into separate functions. `vulture --min-confidence 80` and `bandit -c pyproject.toml -ll` report nothing on it. Measured on the implemented helper with the split: 16 functions, all rank A.
- The agent guarantee `test_agent_layer_rag_sqlite_access_only_in_maintenance_service` cannot be decided from `sqlite3.connect` call sites alone, because `scripts/agent/` creates no connection (Plan evidence, `Confirmed` item); the decision has to cover the sanctioned factory call `db.helper.SQLiteHelper` as well. Naming that symbol in the helper is a policy decision, which this procedure places in the test, so either the helper takes the call names to resolve as an argument or its three responsibilities gain the factory decision.
- `connection_call_sites` matches a bare `connect(...)` call without checking its binding origin, which is broader than the three bindings this procedure names. No such call site exists in the scanned directories at current HEAD (`scripts/shared/mcp_dedup.py:168` is comment text), so this is a latent false-positive path, not a current failure.
- `ConnectionCallSite.module` is derived from the path shape (`path.parts[2:-1]`), which resolves only for an absolute path under `scripts/`; on a fixture parsed from a temporary file it names an unrelated module, so the test must not assert `module` for a fixture path, or the helper must take the module name from the caller. Resolved in the implementation: `ModuleDecision` carries no module name and the boundary test derives it from `decision.path.relative_to(ROOT)`, so the helper does not depend on the path shape and a fixture path names itself.

## Design decisions

- The helper returns decisions (resolved names, call sites), not verdicts. The rule sets — which package pairs are forbidden, which modules own a database — stay in the boundary test, so one module holds the policy and the other the parsing.
- Call resolution covers three bindings: the module name `sqlite3`, an alias bound to it (`import sqlite3 as s3`), and a `from sqlite3 import connect` binding. A call inside a function body is found by walking the tree, which is what makes the wrapper case detectable.
- Import resolution covers `import x as y` and `from x import y`, and resolves to the forbidden package by the dotted name the parser sees, not by the alias.

## Alternatives considered

- Put the parsing inside the boundary test: rejected, the test would then mix the rule sets with the parsing and the record shape, and the helper is what the plan names as the target row.

## Implementation
### Target file
`tests/mcp_servers/mdq/_boundary_ast.py` (new)

### Procedure
1. Add `resolve_imports(path)`: parse the file and return the resolved dotted names for `Import` and `ImportFrom` nodes.
2. Add `connection_call_sites(path)` (new): return the call sites whose function resolves to `sqlite3.connect` through the module name, an alias, or a `from sqlite3 import connect` binding, including calls inside function bodies, and the string-constant argument when the target is statically resolvable.
3. Add the exception record `ExceptionRecord` (new) with the fields `rule`, `module`, `reason`, `owner`, `expiry` (`docs/00_governance/governance_03_issue-and-uncertainty-management.md` Exception Record Fields, line 694; the inline record form is at line 702).

### Method

- Parse once per file and keep the module read in the test's existing scan entry point (`_py_files()`), so the helper does not change which directories are scanned.

### Details

- The record is a plain value object; the expiry comparison is done by the test, which is the CI check (`UNK-01`, plan default), so the helper does not add a checker and `tools/TOOL_DESCRIPTIONS.md` does not change.

## Compatibility considerations

- No `scripts/` module changes, so the module-size gate and the diff-scoped coverage gate have no production lines to measure.
- `ruff` and `mypy` run over `tests/` in the full sequence, so the helper is held to the same typing standard as the test.

## Security considerations

- `N/A: test-only change.`

## Rollback considerations

- `N/A: revert the commit.`

## Validation plan

- `uv run pytest tests/mcp_servers/mdq/test_mdq_rag_boundary.py -m repo_scan` (the cases that exercise the helper)
- `uv run ruff check tests/mcp_servers/mdq/_boundary_ast.py && uv run mypy tests/mcp_servers/mdq/_boundary_ast.py`
- Full sequence per `rules/toolchain.md`.

## Completion criteria

- Alias imports and wrapper connection creation are resolved from the parsed tree, comment text is not, and the record shape carries the five governance fields (`AC-2`).

## Out of Scope

- The rule sets, the exception records, the expiry and missing-module checks, and the `repo_scan` marker (`tests/mcp_servers/mdq/test_mdq_rag_boundary.py`, row 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261130-114157 | 20261130-114157 | Plan Phase 3 Review findings recorded in Assumptions: agent guarantee needs the factory call decision; bare connect() matching is broader than the three named bindings; module attribution depends on path shape; radon rank C(16) for connection_call_sites against the Step 5 rank A baseline. The helper is not in the working tree (deleted after the targeted run), so the implementation is outstanding. Implemented as analyze/resolve_imports/call_sites/connection_call_sites; the target names are passed by the test, so the helper resolves names and holds no policy. Rank A achieved by splitting binding resolution and call classification. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261130-114157 | 20261130-114157 | The "Add or update tests" step does not apply: this row has no test module of its own; the cases are in row 3 Run on the recorded copy at /tmp/opencode/review/_boundary_ast.py because the target file is absent: ruff check and ruff format --check clean, mypy clean (explicit invocation; the configured mypy files list does not cover tests/mcp_servers), vulture --min-confidence 80 no findings, bandit -c pyproject.toml -ll no findings, radon cc -s reports C(16) for connection_call_sites. Must be re-run on the restored file. Re-run on the implemented file: ruff and ruff format --check clean, mypy clean, vulture --min-confidence 80 clean, bandit -c pyproject.toml -ll clean, radon cc -s rank A for all 16 functions. |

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
- **Requirement ID**: REQ-002, REQ-003, AC-2
- **Source issue**: `issues/20261119-142131_mdqmcp009_mdq-rag-boundary-rules.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-192529_mdqmcp009_mdq-rag-boundary-rules.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-093131
- **Related target files**: `tests/mcp_servers/mdq/_boundary_ast.py`