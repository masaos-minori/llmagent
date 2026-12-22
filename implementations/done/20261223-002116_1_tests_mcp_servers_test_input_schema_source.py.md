## Goal
- Add a static contract test that fails when an `inputSchema` value in a scanned tools module is not a `build_input_schema(...)` call, with one exception record for `rag_pipeline_tools.py` in the shape the mdq boundary test uses (REQ-001, REQ-002, REQ-003, REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new module `tests/mcp_servers/test_input_schema_source.py` only.
- Not in scope: any `*_tools.py` module or schema; migrating `rag_pipeline` (a later Plan, which removes the record); requiring request models to extend `StrictRequestModel`; the Tool Entry Contract fields.

## Assumptions
- Scanned files: `scripts/mcp_servers/*/*_tools.py` and `scripts/mcp_servers/*/tools_*.py`, parsed with `ast` only; no server module is imported. Checked on the current tree: 14 files and 64 `inputSchema` values; every value is a `build_input_schema(...)` call except the four dictionary literals of `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py` (lines 17, 55, 89, 124). `github/github_tools.py` holds none (it aggregates the `tools_*.py` lists).
- Rule `input-schema-source`: for every dictionary key `"inputSchema"`, every subscript assignment to `["inputSchema"]`, and every keyword argument `inputSchema=`, the value must be a call whose callee is the name `build_input_schema` or an attribute named `build_input_schema`. A dictionary literal, a variable, or another helper call is a finding naming the module and the line.
- `ExceptionRecord` (`rule, module, reason, owner, expiry`) comes from `tests/mcp_servers/mdq/_boundary_ast.py`; the record checks (incomplete, owner not a person, expired, missing module) follow `tests/mcp_servers/mdq/test_mdq_rag_boundary.py:77-170`. The owner and expiry follow that convention (`Masao SUGIMOTO`, `2027-02-28`); the owner may change either in review (Plan UNK-01, non-blocking).
- Importing the record type from the mdq-scoped helper is accepted: the issue asks to reuse the shape, and a later move of the helper changes one import line.
- Overlap judgment: no other open Plan targets this file; the `rag_pipeline` schema-models Plan (mcpconv005) later deletes the record and so depends on this one.

## Design decisions
- A new module beside `test_tool_schema_contract.py`, not an edit of it: that module is a runtime contract over an explicit module list; this one is a static scan over a directory.
- The analysis is the pure function `find_violations(source, module)` over source text, so the negative tests use synthetic source and the shipped scan calls the same function.
- The record is satisfied only while its module still has a finding: a record for a module with no finding fails, so no record outlives its finding.
- The record checks are written locally (small functions) instead of imported from the mdq test module, which is a test module and not a helper; only the `ExceptionRecord` type is imported.

## Alternatives considered
- Extend `test_tool_schema_contract.py`: rejected, different input and failure mode.
- A tool under `tools/`: rejected, it would need a `TOOL_DESCRIPTIONS.md` row, a gate mapping, and tool tests for a check that runs in the normal suite.

## Implementation
### Target file
`tests/mcp_servers/test_input_schema_source.py` (new)

### Procedure
1. Create the module with the docstring, the marker, `find_violations` (new), the file collector, and the record checks.
2. Add the shipped-tree test and the synthetic negative tests.
3. Run the module, the schema contract test, and the taxonomy check.

### Method
- Module docstring: purpose, the rule, and `Source plan: plans/done/20261222-221723_mcpconv004_input-schema-source-rule.md`. Marker: `pytestmark = pytest.mark.contract`.
- Imports: `ast`, `datetime.date`, `pathlib.Path`, `pytest`, and `ExceptionRecord` from `tests.mcp_servers.mdq._boundary_ast`.
- `RULE` (new): the string `input-schema-source`. `EXCEPTIONS` (new): a tuple with one `ExceptionRecord` for `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`, a reason naming the `rag_pipeline` schema-models work and that its four schemas are dictionary literals, owner `Masao SUGIMOTO`, expiry `date(2027, 2, 28)`.
- `find_violations` (new): `find_violations(source: str, module: str) -> list[str]` parses the source and returns one text per offending value, `f"{module}:{line}: inputSchema is not a build_input_schema() call"`.
- `is_build_input_schema_call` (new): true for an `ast.Call` whose function is the name or an attribute named `build_input_schema`.
- `tools_modules` (new): `tools_modules() -> list[Path]` returns the sorted union of the two glob patterns under `scripts/mcp_servers`.
- `record_problem` (new): `record_problem(record, root, today) -> str` returns the first problem: a missing field, an owner in `("Team", "Unassigned")`, an expiry before `today`, or a module that is not a file under `root`; an empty string when the record is valid. `today` is a parameter so the negative tests can pin it.
- `scan_problems` (new): `scan_problems(sources: dict[str, str], records, root, today) -> list[str]` combines the violations of modules without a record, the record problems, and the problem for a record whose module has no finding.

### Details
- Walk the whole tree with `ast.walk`: handle `ast.Dict` (constant key `"inputSchema"`), `ast.Assign` to a subscript with the constant `"inputSchema"`, and `ast.Call` keywords named `inputSchema`.
- Module names in findings and records are repository-relative paths (`scripts/mcp_servers/...`), as in the mdq precedent.

### Companion test files
- N/A: the module is itself the test; its cases are in the same file.
  - `test_shipped_tools_modules_follow_the_rule`: `scan_problems` on the real tree is empty with the one record (AC-1).
  - `test_scan_covers_both_filename_patterns`: the collected list includes a `*_tools.py` and a `tools_*.py` file, and `len(tools_modules()) >= 14`, so a new tools module does not break the test.
  - `test_dictionary_literal_is_a_finding` and `test_value_not_from_build_input_schema_is_a_finding`: synthetic source (a literal; a variable; another helper call) reports the module and line in a module without a record (AC-2).
  - `test_subscript_and_keyword_forms_are_checked`: `tool["inputSchema"] = {...}` and `dict(inputSchema=...)` are findings.
  - `test_build_input_schema_call_forms_pass`: the name form and an attribute form pass.
  - `test_expired_record_fails`, `test_incomplete_record_fails`, `test_missing_module_record_fails`, `test_record_without_a_finding_fails`: each fails the record check (AC-3).
  - `test_scan_imports_no_server_module`: `sys.modules` gains no `mcp_servers.*_tools` module during the scan (AC-4).

## Compatibility considerations
- Test-only file; no public contract changes.

## Security considerations
- The test reads repository sources and writes nothing.

## Rollback considerations
- Revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Command | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/test_input_schema_source.py` | Contract test on the shipped tree plus synthetic negatives | `uv run pytest tests/mcp_servers/test_input_schema_source.py -q` | Passes; each negative case fails its check as designed |
| Schema contract | Existing test unchanged | `uv run pytest tests/mcp_servers/test_tool_schema_contract.py -q` | Passes without edits |
| Taxonomy and static | marker, ruff, mypy | `uv run python tools/check_test_taxonomy.py`, `uv run ruff check tests/mcp_servers/test_input_schema_source.py`, `uv run mypy tests/mcp_servers/test_input_schema_source.py` | Clean |
| No production change | scope | `git diff --stat -- scripts config` | Empty |

## Completion criteria
- The check passes on the current tree with exactly one exception record (AC-1).
- It fails for a dictionary-literal `inputSchema` and for a value from anything other than `build_input_schema()`, and for an expired, incomplete, missing-module, or finding-less record (AC-2, AC-3).
- The test imports no server module and `git diff --stat -- scripts config` is empty (AC-4).

## Out of Scope
- Any tools module or schema change; `rag_pipeline` migration; `StrictRequestModel` requirements.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement `find_violations` (new), the collector, the record checks, and the shipped-tree test | Completed | 20261223-003426 | 20261223-003426 | test module implemented; ruff, format, mypy clean |
| 2 | Add the exception record and the synthetic negative tests (Companion test files) | Completed | 20261223-003426 | 20261223-003426 | exception record for rag_pipeline_tools.py plus synthetic negatives: literal, non-helper value, subscript and keyword forms, expired, incomplete, missing module, finding-less record |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the taxonomy check | Completed | 20261223-003426 | 20261223-003426 | 31 tests pass with test_tool_schema_contract; taxonomy clean; full suite 20416 passed, 1 failed (audit_store maintenance backup, tmp-dir race; passes alone and as a directory); scripts/config diff empty |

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
- **Requirement ID**: REQ-001 (every inputSchema is a build_input_schema call or covered by a record), REQ-002 (ast-only scan of `*_tools.py` and `tools_*.py`), REQ-003 (exception record with five fields; expired, incomplete, missing, finding-less records fail), REQ-004 (literal and non-helper values are findings; synthetic negatives)
- **Source issue**: issues/20261222-100231_mcpconv004_input-schema-source-rule.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-221723_mcpconv004_input-schema-source-rule.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-002116
- **Related target files**: `tests/mcp_servers/test_input_schema_source.py`
