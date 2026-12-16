## Goal

- Delete the `scripts/rag/mcp/` package, whose only file is this 34 B docstring `__init__.py`, so the rag layer stops carrying an empty namespace that no importer and no contract uses (REQ-002).

## Scope

**Release unit**: both no-code modules removed with their gate entries

## Assumptions

- Verified at HEAD 146f02001: `scripts/rag/mcp/` contains exactly one file (`__init__.py`, 34 B, one line: `"""scripts/rag/mcp/__init__.py"""`) plus `__pycache__/`, and `rg -n "rag\.mcp|rag/mcp" scripts tests docs config .importlinter` matches only the file's own docstring and the baseline row `rag/mcp/__init__.py` at `tools/check_docstrings_baseline.txt:221`.
- Verified at HEAD 146f02001: no `.importlinter` contract names `rag.mcp`, `rag.maintenance`, `rag.models_config`, or `rag.types` (`rg -n "rag\.(mcp|maintenance|models_config|types)" .importlinter` returns 0 matches; the layer contracts match these modules through wildcards), so deleting the package cannot break a kept contract.
- Verified at HEAD 146f02001: the MCP-facing rag surface lives in `scripts/mcp_servers/rag_pipeline/` and does not import `rag.mcp`, which is why `tests/tools/test_generate_reference_table.py` is expected to stay green unchanged (Plan row evidence).
- No closed Plan targets this file, so nothing gates the deletion.

## Design decisions

- Delete the whole package rather than leaving an empty `__init__.py`: an empty package recreates the placeholder pattern seq 01 removes, and the Plan forbids keeping a module whose only content is a docstring (Plan Design decision 3, REQ-002).
- Pair the deletion with its baseline row (seq 04) and its guard `test_rag_mcp_package_removed` (seq 05) in commit 1, the same unit that removes the sibling placeholder (Plan Release unit 1 reason).

## Alternatives considered

- Keep the package as a namespace for a future rag MCP bridge: rejected - the MCP rag surface already exists in `scripts/mcp_servers/rag_pipeline/`, and no code or config references `rag.mcp` (Plan Design decision 3).
- Delete only `__init__.py` and leave the directory: rejected - git tracks files, not directories, and the leftover `__pycache__` would leave a visible empty package without a docstring, which is not a state any checker can reason about.

## Implementation

### Target file
`scripts/rag/mcp/__init__.py`

### Procedure

1. Re-locate the package and confirm `__init__.py` is its only tracked file (Plan Phase 1).
2. `git rm scripts/rag/mcp/__init__.py`, which removes the last tracked file in `scripts/rag/mcp/` (Plan Phase 2, REQ-002).
3. Commit it with seq 01, seq 02, seq 04, and seq 05 as commit 1 (Plan REQ-003).
4. Run `uv run python tools/check_docstrings.py`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run pytest tests/tools/test_generate_reference_table.py -q` (Plan Phase 2 gate list).

### Method

- One whole-file deletion; the `scripts/rag/mcp/` directory disappears from the tree once git drops its only tracked file.

### Details

- The docstring is `"""scripts/rag/mcp/__init__.py"""`, which is why the baseline records the file as `missing separator` at `:221` and why deleting the file makes that row unresolvable - the reason seq 04 must delete it in the same commit (Plan row evidence, AC-2).
- `tools/generate_reference_table.py` derives its rag inventory from importable modules, so a deleted package simply leaves the inventory; the `--check` run must stay green (Plan row evidence).

## Compatibility considerations

- No import statement, contract, config key, or docs page names `rag.mcp`, so nothing outside the baseline row needs an edit (Plan Predictable fallout check).
- `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` is verified to need no edit, because it inventories config files rather than rag modules (Plan Predictable fallout check).

## Security considerations

- No behavior is removed: the package declares nothing, so no capability disappears (Plan REQ-002).

## Rollback considerations

- Reverting commit 1 restores the package with its baseline row and guard; the reference-table and contract runs are order independent (Plan Release unit 1 reason).

## Validation plan

- `scripts/rag/mcp` does not exist, and `rg -n "rag\.mcp|rag/mcp" scripts tests docs config` returns no match (AC-2).
- `tools/check_docstrings_baseline.txt` contains no `rag/mcp` row and `uv run python tools/check_docstrings.py` prints no `STALE BASELINE ENTRIES` block (AC-2, AC-6).
- `PYTHONPATH=scripts uv run lint-imports` still reports the same kept-contract count as the Plan Phase 1 baseline, and `uv run pytest tests/tools/test_generate_reference_table.py -q` is green (AC-2).

## Completion criteria

- `scripts/rag/mcp/` no longer exists, the baseline holds 255 rows with no `rag/mcp` row, `test_rag_mcp_package_removed` passes, and the contract and reference-table runs are unchanged (REQ-002; AC-2).

## Out of Scope

- the baseline row deletion itself (seq 04); the guard test (seq 05); `scripts/mcp_servers/rag_pipeline/` and its models, which this Plan verifies need no edit.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the package and confirm `__init__.py` is its only tracked file (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | REQ-002 evidence executed in piprev013 commits 7ffc363ea |
| 2 | `git rm scripts/rag/mcp/__init__.py` | Completed | 2026-12-16 | 2026-12-16 | REQ-002, AC-2 executed in piprev013 commits 7ffc363ea |
| 3 | Run the docstring, contract, and reference-table checks | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-2, AC-6 executed in piprev013 commits 7ffc363ea |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | —

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-002
- **Source issue**: issues/done/20261214-204013_piprev013_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-140156_piprev013_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-030719
- **Related target files**: `scripts/rag/mcp/__init__.py`

## Execution Result (2026-12-16)
- Verified at HEAD 287ba4fb4: 34 B, the package's only file; `rag\.mcp|from rag import mcp` over scripts, tests, docs, config, registry, and .github returns nothing outside the baseline row; the generator-name comment at `tests/tools/test_generate_reference_table.py:5,116` is not a module reference and stays as written.
- Executed in Commit 1 (7ffc363ea) by `git rm`, with the package directory removed after clearing its `__pycache__` build output so `import rag.mcp` cannot resolve as a namespace package.
- Gates: `test_rag_mcp_package_removed` passes; `tests/tools/test_generate_reference_table.py` 34 passed unchanged; 10 contracts kept (no contract named `rag.mcp`).
