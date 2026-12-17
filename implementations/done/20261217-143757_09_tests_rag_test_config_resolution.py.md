## Goal
Rewrite the `_adapter_cfg` docstring at `:267` of `tests/rag/test_config_resolution.py` so it names the real path its shape models instead of the nonexistent `build_rag_cfg_adapter` (REQ-002: correct the stale docstring; REQ-003: change nothing else).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the single docstring line of `_adapter_cfg`. Out of scope: every other line and file.

## Assumptions
- The shape models a service-shaped config without `rag_db_path`, completed by `module_cfg` layering: `scripts/rag/pipeline.py:108` forwards `module_cfg` to `resolve_rag_config` and `scripts/rag/config_resolution.py:188-206` documents the layering (checked in the Plan's Step 3).
- No production caller passes `module_cfg=` today (`rg "module_cfg=" scripts` matches only `scripts/rag/pipeline.py:108`), so the docstring must describe the layering contract, not a production caller.
- The two callers are `test_module_cfg_layers_below_cfg_and_fills_missing` and `test_service_shape_resolves_module_cfg_db_path`; re-read both before editing.

## Design decisions
- Name only symbols that exist under `scripts/`: `resolve_rag_config`, `RagPipeline`, `module_cfg`, `rag_db_path`.
- Keep the docstring a single sentence on one line.

## Alternatives considered
N/A: a docstring rewrite with one correct target text.

## Implementation
### Target file
`tests/rag/test_config_resolution.py`

### Procedure
1. Re-read the two `_adapter_cfg` callers in `tests/rag/test_config_resolution.py`.
2. Replace the docstring at `:267` with: `"""Service-shaped RagConfig lacking rag_db_path; resolve_rag_config(..., module_cfg=...) completes it by layering."""`
3. Confirm each named symbol with `rg` under `scripts/`.

### Method
Single-line docstring replacement; the function body is untouched.

### Details
- The wording may be adjusted for line length, but it must not cite a builder and must name only the symbols above.

## Compatibility considerations
N/A: docstring only.

## Security considerations
N/A: no security-relevant change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg build_rag_cfg_adapter scripts tests docs` reports no match.
- `rg -n "def resolve_rag_config|class RagPipeline|module_cfg" scripts/rag` finds the named symbols.
- `uv run pytest tests/rag/test_config_resolution.py -q` passes and `uv run ruff check tests/rag/test_config_resolution.py` is clean.

## Completion criteria
- The docstring names no nonexistent symbol, and the file's collected case count is unchanged.

## Out of Scope
- The `_adapter_cfg` body, the other tests in the file, and any `scripts/` or `tools/` file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-145738 | 20261217-145738 | Files: tests/rag/test_config_resolution.py; stale check clean |
| 2 | Run the validation sequence (`rules/toolchain.md`) and the Validation plan checks | Completed | 20261217-145739 | 20261217-145739 | ruff and gates clean; tests/rag 1104 passed, 1 unrelated pre-existing failure (ignored leftover scripts/rag/mcp); case count 1105 unchanged; full suite once at batch end |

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
- **Requirement ID**: `REQ-002`, `REQ-003`
- **Source issue**: issues/20261216-192753_testfix001_rag-fixture-namespace-residue.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-142844_testfix001_rag-fixture-namespace-residue.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-143757
- **Related target files**: `tests/rag/test_config_resolution.py`
