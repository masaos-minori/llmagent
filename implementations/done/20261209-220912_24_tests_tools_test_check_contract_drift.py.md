## Goal

Create the unit-test module for `tools/check_contract_drift.py` with a passing fixture and a drifting fixture for
each of the three sub-checks, so the CI gate row added by rows 26-29 has regression coverage (REQ-008).

## Scope
**Release unit**: N/A: not part of a release unit

- New file `tests/tools/test_check_contract_drift.py` (does not exist at HEAD `70d4833ce`).
- Six fixture-based tests: two per sub-check (tool registry, config-versus-DTO, artifact writer/reader).
- One live-repository test asserting the checker reports no drift against the real tree.
- No production file is touched, and no test in this module imports anything under `scripts/`.

## Assumptions
- Rows 22 and 23 land first; the tests import the sub-check functions and `Issue` from
  `tools.check_contract_drift` and the mapping containers from `tools._contract_manifests`.
- The established pattern in this directory is direct-function-call testing against small in-memory or
  `tmp_path` fixtures, with the real repository corpus asserted clean exactly once
  (`tests/tools/test_check_auto_check_inventory.py:1-10` states this rule explicitly and implements it against
  `ROOT_DIR`).
- `tools/` is not a test-taxonomy classified area (`tools/check_test_taxonomy.py:66-70` lists only
  `tests/agent`, `tests/shared`, `tests/mcp_servers/mdq`), so no taxonomy marker is required; the repository's
  `tests/tools/test_check_*.py` modules carry none.
- The checker exposes a `--root` override (row 23's Design decisions), which is how the fixture-tree tests point
  it at a `tmp_path` tree; the alternative is calling each sub-check function directly with a `root` argument,
  which is what the neighbouring test module does and is the preferred form here.
- Frozen row 24 cites the naming convention `tests/tools/test_check_*.py` and
  `tests/tools/test_detect_stale_references.py` as the example; both are confirmed at HEAD.

## Design decisions
- Call the sub-check functions directly with a `tmp_path` root instead of invoking `main()` through
  `subprocess`: the assertions are about which findings a fixture produces, and a subprocess adds a parse-the-
  stdout step that hides the finding records. One test does assert `main()`'s exit code, because exit 1 is part
  of AC-007.
- Build fixtures as literal file contents written into `tmp_path` (a two-entry `tool_catalog.toml`, a
  three-field dataclass, a small writer function and reader function) rather than copying real repository files:
  a fixture that mirrors the real corpus would drift with it and stop being a controlled test.
- Assert on the finding's key and both file paths instead of the full message string: AC-007 requires the key
  and both sources, and a whole-message assertion would couple the test to wording.
- Keep one live-repository test, not three: the neighbouring module documents that the real corpus is asserted
  clean exactly once, and three live assertions would triple the runtime for the same guarantee.

## Alternatives considered
- Parametrize the six fixture tests from one fixture table — rejected: each sub-check has a different fixture
  shape (TOML plus Python source plus dict literals), and a shared parametrization would need a fixture builder
  per shape with no gain.
- Add the tests to `tests/tools/test_check_docs_consistency_checks.py` — rejected: that module covers a
  different tool, and row 24 names a dedicated module per the repository's one-test-module-per-checker pattern.
- Mark the module `pytest.mark.contract` — rejected: the marker requires a requirement citation registered in
  `pyproject.toml` and applies only inside taxonomy classified areas
  (`tools/check_test_taxonomy.py:19-24`, `:66-70`).

## Implementation
### Target file
`tests/tools/test_check_contract_drift.py` (new)
### Procedure
- Write the module docstring naming the tool under test and the fixture pattern, then import the three sub-check
  functions, `Issue`, `main`, and `ROOT_DIR` from `tools.check_contract_drift`.
- Add `_write(root, rel, text) -> Path` helper that creates parent directories and writes fixture content.
- Tool-registry tests: a `tmp_path` root containing a `config/tool_catalog.toml` with one server whose
  `owned_tools` matches a `scripts/mcp_servers/demo/demo_tools.py` `TOOL_LIST` literal (passing fixture), then
  the same tree with one extra tool name in the catalog (drifting fixture) asserted to report that name and both
  paths.
- Config-DTO tests: a fixture config file whose keys match a fixture dataclass's fields, then a drifting fixture
  with an undocumented key, asserted to name the key and both files. Where a sub-check consults the row 22
  mapping keyed by real config paths, drive the fixture by patching the mapping entry's paths onto the fixture
  files with `monkeypatch.setattr` rather than inventing new mapping entries.
- Artifact-pair tests: a fixture writer function containing a payload dict literal and a fixture reader function
  containing a `required_keys` set literal plus an `ENVELOPE_KEYS` assignment (passing fixture), then a drifting
  fixture where the writer emits a key the reader does not read (and a second variant where the reader requires a
  key no writer emits).
- Add one `main([...])` test asserting the return value is 1 when a drifting fixture is passed via `--root`, and
  one live test asserting `main([f"--root{...}"])`-style invocation against `ROOT_DIR` returns 0.
### Method
New test module: one fixture helper, three test classes with two tests each, plus two `main()` tests; no
conftest change and no `scripts/` import.
### Details
- Fixture Python sources must be syntactically valid because the checker parses them with `ast`; write them as
  dedented string constants.
- Fixture TOML is parsed by the checker with `tomllib`, so the fixture must be real TOML text, not a Python dict
  dumped to JSON.
- Use `monkeypatch.setattr` on the mapping container only where a fixture must replace a real repo-relative
  path; the mapping itself is asserted in its own test (`tools/_contract_manifests.py` coverage named in row 22's
  validation plan) rather than restated here.

## Compatibility considerations
- New test file only.
- The live-repository test depends on rows 1-21 having landed, because the artifact and config comparisons are
  only green after the alignment phase (Plan Phase order and Release units note).

## Security considerations
N/A: test-only file. Fixtures are inert source text parsed by `ast`; nothing executes fixture code.

## Rollback considerations
N/A: delete the file (it is created by this Plan) together with the checker (row 23) and its registration rows.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| New tests | `uv run pytest tests/tools/test_check_contract_drift.py` | all tests pass |
| Mutation check | delete one `owned_tools` entry from `config/tool_catalog.toml` locally, run the live test, then revert | the live test fails (AC-007) |
| Exit code | `uv run python tools/check_contract_drift.py --root <fixture dir with drift>`; `echo $?` | `1` |
| Discovery | `uv run pytest tests/tools/ --collect-only -q` | the new module is collected |
| Lint | `uv run ruff format --check tests/tools/test_check_contract_drift.py`; `uv run ruff check tests/tools/test_check_contract_drift.py` | clean |

## Completion criteria
- Each sub-check has a passing fixture and a drifting fixture, and the drifting fixture produces a finding naming
  the mismatched key and both source files (AC-008).
- A run against the real repository returns 0.
- `main()` returns 1 for a drifting root.

## Out of Scope
- `tools/check_contract_drift.py` (row 23) and `tools/_contract_manifests.py` (row 22).
- The registration rows 25-29 and 34.
- Coverage of `tools/check_docs_consistency.py`, which `tests/tools/test_check_docs_consistency_checks.py`
  already owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module with the fixture helper and the tool-registry tests | Completed | 20261210-014123 | 20261210-014123 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; TOOL_REGISTRY_SOURCES typed as dict of ToolRegistrySource and github mapped to its split-layout directory per the generate_reference_table precedent; live checker green; 11 tests plus mutation check passed; ruff/mypy/bandit clean |
| 2 | Add the config-versus-DTO tests | Completed | 20261210-014123 | 20261210-014123 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; TOOL_REGISTRY_SOURCES typed as dict of ToolRegistrySource and github mapped to its split-layout directory per the generate_reference_table precedent; live checker green; 11 tests plus mutation check passed; ruff/mypy/bandit clean |
| 3 | Add the artifact writer/reader tests | Completed | 20261210-014123 | 20261210-014123 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; TOOL_REGISTRY_SOURCES typed as dict of ToolRegistrySource and github mapped to its split-layout directory per the generate_reference_table precedent; live checker green; 11 tests plus mutation check passed; ruff/mypy/bandit clean |
| 4 | Add the `main()` exit-code test and the live-repository test | Completed | 20261210-014123 | 20261210-014123 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; TOOL_REGISTRY_SOURCES typed as dict of ToolRegistrySource and github mapped to its split-layout directory per the generate_reference_table precedent; live checker green; 11 tests plus mutation check passed; ruff/mypy/bandit clean |
| 5 | Run the mutation check and the validation sequence (`rules/toolchain.md`) | Completed | 20261210-014123 | 20261210-014123 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; TOOL_REGISTRY_SOURCES typed as dict of ToolRegistrySource and github mapped to its split-layout directory per the generate_reference_table precedent; live checker green; 11 tests plus mutation check passed; ruff/mypy/bandit clean |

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
- **Requirement ID**: REQ-008 (unit tests with a passing and a drifting fixture per sub-check)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `tests/tools/test_check_contract_drift.py`
