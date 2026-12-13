## Goal

- Make `python_nodes` in `tools/_compat_leftover_phrases.py` skip `ast.parse` for content that contains none of the literals every AST rule can react to, so the three AST stages stop paying a parse cost on the 1,352 of 1,457 `.py` files that cannot produce an AST finding (`REQ-002`).

## Scope
**Release unit**: checker speed-up pair

- Phases 2 and 3 of that unit: this row and `tools/check_compat_shims.py` (procedure `20261213-222718_03`) land as one schedulable pair, because the guard's literal set is only exercised through the checker's `check_all` dispatch.
- In scope: `python_nodes` (`tools/_compat_leftover_phrases.py:113-123`) and its one-line import of the anchor set from procedure `20261213-222718_01`.
- Out of scope: every AST rule body (`check_mcp_health_reexport_import`, `check_contract_guards`, `check_gateless_discovery_construction`), the leftover-phrase tables, the checker call sites (procedure `20261213-222718_03`), and the tests (procedure `20261213-222718_05`).

## Assumptions

- The Plan's premise (`Assumptions`): an AST rule can only fire on syntax that contains one of the guarded names, so content without any of them yields no AST finding. The anchor set is therefore the union of the names in the guard tables (`tools/_compat_leftover_phrases.py:83-95`) plus the names the two rule bodies match (`tools/_compat_leftover_phrases.py:311-341`, `tools/check_compat_shims.py:493-511`): `mcp_config`, `McpToolDiscoveryService`, `WorkflowDef`, `RetryPolicy`, `begin_stage_if_new`.
- `check_attempts_ddl_nullability` (`tools/_compat_leftover_phrases.py:265-288`) is string-based (it inspects the DDL text, not a tree), so it is unaffected by this guard and needs no anchor. Verified at `06fdd8112`.
- A measured 5.77 s to 0.77 s saving for the guarded-parse variant, with the same 3 findings, is the Plan's probe evidence; at `06fdd8112` the anchor set matches 105 of 1,457 `.py` files, so the expected saving is on 1,352 files.
- The `@lru_cache(maxsize=1)` on `python_nodes` (`tools/_compat_leftover_phrases.py:112`) is keyed on the content string and stays; the guard runs before the parse inside the cached function, so the cache semantics are unchanged.

## Design decisions

- Guard inside `python_nodes`, not in each caller: the function is the shared parse the three AST stages reuse (`tools/check_compat_shims.py:38-43` imports it and `:493-511` uses it directly), so one guard covers every current and future call site, and a new AST rule inherits the skip automatically.
- The literal set lives in `tools/_compat_pattern_prefilter.py` (`AST_RULE_ANCHORS`, procedure `20261213-222718_01`) and this module imports it, keeping the dependency one-way: the prefilter imports nothing from `tools/`, so no import cycle appears and `lint-imports` sees no new contract violation.
- Anti-drift for a future AST rule is the parity test in procedure `20261213-222718_05`, which asserts every class, parameter and module name this module's guard tables and rule bodies react to appears in `AST_RULE_ANCHORS`. That replaces the rejected alternative of reading the tables at import time (it would make the dependency cyclic).
- Return shape is unchanged: `tuple[ast.AST, ...]`, empty tuple on a skip and empty tuple on `SyntaxError`. No caller distinguishes the two, and no caller must.

## Alternatives considered

- Guarding per caller (`check_contract_guards`, `check_mcp_health_reexport_import`, `check_gateless_discovery_construction`): rejected — three duplicated tests, and a fourth rule added later would silently miss the guard, which is the exact risk the Plan's `Risks` names.
- Passing `filepath` into `python_nodes` and branching on the suffix: rejected — every current caller already filters on `.py` before calling, the signature is public to the checker, and the change would break the existing test that calls `python_nodes` with content strings.
- Replacing `ast.parse` with a cheaper tokenizer-based walk: rejected as out of scope; the Plan fixes the cost by skipping the parse, not by making it cheaper, and `REQ-004` forbids any change to what is checked.

## Implementation
### Target file
`tools/_compat_leftover_phrases.py` (modify)

### Procedure
1. Add the import: `from tools._compat_pattern_prefilter import needs_ast_parse` (place it with the module's existing standard-library imports, ordered per ruff `I` rules).
2. In `python_nodes`, before `ast.parse`, return `()` when `needs_ast_parse(content)` is false; keep the `@lru_cache(maxsize=1)` decorator and the `except SyntaxError: return ()` arm byte-for-byte.
3. Update only the `python_nodes` docstring to state the skip and why it is provably safe (no anchor -> no AST rule can produce a finding), and name the anchor set's home module so a future AST-rule author knows where to add a literal.
4. Record the Phase 2 measurement: the three AST stages' wall times and finding counts over the current corpus before and after the guard (`REQ-002`), in the commit message.

### Method
- Read the current function at `tools/_compat_leftover_phrases.py:112-123` and keep its shape: the guard is one `if not needs_ast_parse(content): return ()` line plus docstring text, roughly 120-160 B added to a 14,319 B file that has no baseline entry and sits far below the 32,768 B gate.
- Apply the `rules/toolchain.md` impact-radius check before editing: `python_nodes` is imported only by `tools/check_compat_shims.py` (`tools/check_compat_shims.py:38-43`); `rg -l '\bpython_nodes\b' tests/` counts the test files that could be affected — run it and record the count.
- Derive the expected anchor set from this module's own tables while writing (`GUARDED_DATACLASS_DEFAULTS`, `GUARDED_DEFAULTED_PARAMS`, `_MCP_HEALTH_REEXPORT_NAMES`) and cross-check it against the prefilter module's `AST_RULE_ANCHORS` rather than trusting either list.
- Do not change `check_contract_guards`, `check_dataclass_field_defaults`, `check_optional_guarded_params`, `check_attempts_ddl_nullability`, `check_mcp_health_reexport_import`, `check_historical_doc_phrases`, `check_leftover_phrases` or the tables: their behavior is the thing being preserved.

### Details
- The skip is a plain lowercased substring test on the whole content string; it runs on every file the checker visits, so it must stay a single `any(...)` over a five-element frozenset (`needs_ast_parse` in procedure `20261213-222718_01`), not a regex.
- The `lru_cache` key is the content string, so a skipped file caches `()` exactly as a syntax-error file caches `()` today; nothing about `maxsize=1` changes, and no new cache is added.
- `mypy --no-namespace-packages tools` must stay clean: the import is a private-module import within the `tools` package, the same shape `tools/check_compat_shims.py:38-43` already uses.
- Keep comments and docstrings in English, line length 88 (`rules/coding.md` Mandatory conventions).

## Compatibility considerations

- No signature change, no new public name, no behavior change for content that contains an anchor: findings and their strings are identical, which is what `AC-2` and procedure `20261213-222718_05`'s planted positives assert.
- Depends on procedure `20261213-222718_01` landing first (the import target must exist); `tools/TOOL_DESCRIPTIONS.md` registration of the new helper is procedure `20261213-222718_04` and must land in the same commit series, or `tools/check_tool_descriptions_sync.py:131-140` fails.
- `deploy/deploy.sh` needs no change: this file is rsynced with `tools/` and no `scripts/` or `config/` file is touched (`rules/tool-gates.md`, Plan `Phase 7`).
- Python 3.13 and 3.14 both appear in this repository's runtimes (`AGENTS.md` Environment); the guard uses no version-specific API.

## Security considerations

- N/A: no new I/O, no subprocess, no dynamic execution. The only risk is a weakening of the gate, which the parity test and the planted positives in procedure `20261213-222718_05` cover.

## Rollback considerations

- Revert the one-line guard and the import: with the prefilter module still present but unused, the checker returns to parsing every file, so behavior is exactly the pre-change state. Reverting without also reverting procedure `20261213-222718_01` and `20261213-222718_04` leaves an unimported helper file, which `tools/check_tool_descriptions_sync.py` still accepts because its Index row remains.

## Validation plan

- `uv run pytest tests/tools/test_check_compat_shims.py -q -k ast_guard` — the planted positive per AST rule plus the none-of-the-literals case (added by procedure `20261213-222718_05`) pass, exit 0.
- `uv run pytest tests/tools/test_check_compat_shims.py -q` — the existing 113 nodes stay green, exit 0 (`REQ-008`).
- `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols` — `All checks passed`, exit 0, with the AST stage wall time recorded before and after (`REQ-002`).
- `uv run ruff format --check tools/_compat_leftover_phrases.py`, `uv run ruff check tools/_compat_leftover_phrases.py`, `uv run mypy --no-namespace-packages tools` — clean, exit 0 (`rules/toolchain.md` sections 1-2).
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` — exit 0 with `tools/check_module_size_tools_baseline.txt` unchanged (this file is 14,319 B, under the 32,768 B gate).

## Completion criteria

- `python_nodes` returns `()` without calling `ast.parse` for content containing none of the five anchors, and returns the same node tuple as before for content containing one.
- Every AST rule still reports its planted positive, and the live corpus still reports 0 findings (`AC-2`).
- The three AST stages' before/after wall times and finding counts are recorded in the commit message (`REQ-002`).
- The size and static-analysis gates pass with no baseline change.

## Out of Scope

- `tools/_compat_pattern_prefilter.py` (procedure `20261213-222718_01`), `tools/check_compat_shims.py` (procedure `20261213-222718_03`), `tools/TOOL_DESCRIPTIONS.md` (procedure `20261213-222718_04`), `tests/tools/test_check_compat_shims.py` (procedure `20261213-222718_05`), `docs/00_governance/governance_04_documentation-checks.md` (procedure `20261213-222718_06`), `rules/tool-gates.md` (procedure `20261213-222718_07`).
- The AST rule bodies themselves, the leftover-phrase tables, and any change to what the checker inspects (`REQ-004`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Guard `python_nodes` with `needs_ast_parse` per Procedure/Method/Details | Pending | — | — | |
| 2 | Record the Phase 2 before/after AST stage wall times and finding counts | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md` sections 1-2, 6) plus the module-size check | Pending | — | — | |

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
- **Requirement ID**: `REQ-002` (skip `ast.parse` when no guarded literal is present), `REQ-008` (existing suites stay green)
- **Source issue**: `issues/20261212-215343_compatshim001_check-compat-shims-costs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-162301_compatshim001_check-compat-shims-costs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-222718
- **Related target files**: `tools/_compat_leftover_phrases.py`
