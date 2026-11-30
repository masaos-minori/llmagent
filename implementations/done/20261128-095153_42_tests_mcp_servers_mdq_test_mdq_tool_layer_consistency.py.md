## Goal

Classify `tests/mcp_servers/mdq/test_mdq_tool_layer_consistency.py` as `contract`: the four-layer tool-definition guardrail is a documented contract; the `REQ-003` citation the plan recorded as missing is present at current HEAD, because the module names the Canonical Source Registry path `scripts/mcp_servers/` at line 13 (`REQ-003`, `AC-3`).

## Scope
**Release unit**: mdq-taxonomy-gate

- One module-level `pytestmark` line is added; no assertion or fixture in the module changes.
- No citation clause is written: the registry path the module already names at line 13 is an accepted form, so this row is the marker line only.

## Assumptions

- `contract` is the classification the plan records for this module.
- `tests/mcp_servers/mdq` is not in `CLASSIFIED_AREAS` at current HEAD (`tools/check_test_taxonomy.py:66`, `in_classified_area()` matches by prefix), so this module is judged only after the classified-area addition. That addition is the same release unit (`mdq-taxonomy-gate`, plan Phases 4 and 5), so the markers and the gate land in one commit.
- The marker is written through `tools/apply_test_taxonomy_markers.py` from a records JSON array (plan Phase 4); the tool places the marker after the module-level import block and writes nothing else, and it refuses a record whose `pytestmark` already exists or whose kind is not registered in `pyproject.toml`.
- `import pytest` is absent today, so the records record needs `add_import: true`.
- Verified at current HEAD with `has_requirement_citation()`: the module names the Canonical Source Registry path `scripts/mcp_servers/` at line 13, which is one of the accepted forms (requirement number, Accepted ADR path, issue path, or a Canonical Source Registry path named in the module text), so no clause is needed.
- The plan recorded the citation as missing because the plan's Assumptions counted only a requirement number, an Accepted ADR path, or an issue path; the registry path the module names is an accepted form as well, and `docs/22_mcp/mcp_04_04_mdq.md` is not a registry entry, so the registry path is what the checker reads here.
- Preflight verification (2026-11-30): tests/mcp_servers/mdq/test_mdq_tool_layer_consistency.py: carries the `registry path scripts/mcp_servers/` citation at line 13, so the procedure's citation step is stale and the row writes the marker only.

## Design decisions

- Classify as `contract` because the four-layer tool-definition guardrail is a documented contract.

## Alternatives considered

- `N/A: one-line classification change; the plan names the marker and the citation.`

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_tool_layer_consistency.py`

### Procedure
1. Add `pytestmark = pytest.mark.contract` after the module-level import block.
2. Leave the docstring, the assertions, and the fixtures as they are: the Canonical Source Registry path `scripts/mcp_servers/` at line 13 is already an accepted form.

### Method

- Applied through `tools/apply_test_taxonomy_markers.py` from the batch records JSON array; the marker line is the only change the tool makes to the module.
- The marker is placed after the import block, not in the docstring, so the registry path the module already names is not touched.

### Details

- Records record: `{"path": "tests/mcp_servers/mdq/test_mdq_tool_layer_consistency.py", "pytestmark": "contract", "add_import": true}`.
- No citation clause is written; the module is judged by its marker plus the registry path it already names.

## Compatibility considerations

- `N/A: test-only change.`
- After classification the CI report step groups this module under `contract` (`AC-6`).

## Security considerations

- `N/A: test-only change.`

## Rollback considerations

- `N/A: revert the commit.`

## Validation plan

- `uv run python tools/check_test_taxonomy.py` — no finding for this module (`AC-3`)
- `uv run pytest tests/mcp_servers/mdq/test_mdq_tool_layer_consistency.py`
- Full sequence per `rules/toolchain.md`.

## Completion criteria

- The module carries exactly one taxonomy marker, `contract`, and the `REQ-003` citation (`AC-3`).

## Out of Scope

- The classified-area addition (`tools/check_test_taxonomy.py`, row 05).
- `tools/apply_test_taxonomy_markers.py` itself, which is not a plan target.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261130-165817 | 20261130-165817 | Plan Phase 4 cycle (tools/apply_phase4_cycle.py): written; tests/mcp_servers/mdq/test_mdq_tool_layer_consistency.py:  10 passed, 1 warning in 0.56s ; the gate sequence is run once at the mdq-taxonomy-gate release-unit boundary |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261130-165817 | 20261130-165817 | Plan Phase 4 cycle (tools/apply_phase4_cycle.py): written; tests/mcp_servers/mdq/test_mdq_tool_layer_consistency.py:  10 passed, 1 warning in 0.56s ; the gate sequence is run once at the mdq-taxonomy-gate release-unit boundary |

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
- **Requirement ID**: REQ-003, AC-3
- **Source issue**: `issues/20261119-142132_mdqmcp010_mdq-release-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-203046_mdqmcp010_mdq-release-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-095153
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_tool_layer_consistency.py`
