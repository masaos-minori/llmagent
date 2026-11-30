## Goal

Classify `tests/mcp_servers/mdq/test_mdq_index_internal_failures.py` as `characterization`: the module cites no requirement source, so its assertions record observed behavior rather than a documented contract (`REQ-003`, `AC-3`).

## Scope
**Release unit**: mdq-taxonomy-gate

- One module-level `pytestmark` line is added; no assertion or fixture in the module changes.
- No citation is added: a `characterization` module does not need one under the classification rule.

## Assumptions

- `characterization` is the classification the plan's 2026-11-30 amendment row records for this module, because no requirement number, Accepted ADR path, archived issue path, or Canonical Source Registry path appears in its docstring (checked 20261130).
- `tests/mcp_servers/mdq` is not in `CLASSIFIED_AREAS` at current HEAD (`tools/check_test_taxonomy.py:66`, `in_classified_area()` matches by prefix), so this module is judged only after the classified-area addition. That addition is the same release unit (`mdq-taxonomy-gate`, plan Phases 4 and 5), so the markers and the gate land in one commit.
- The marker is written through `tools/apply_test_taxonomy_markers.py` from the batch records JSON array (plan Phase 4); the tool places the marker after the module-level import block and writes nothing else, and it refuses a record whose `pytestmark` already exists or whose kind is not registered in `pyproject.toml`.
- The module is one of the 12 under `tests/mcp_servers/mdq/` that the frozen table did not list; AC-3 names every module in the directory, so the row is an amendment rather than a re-scoped row.

## Design decisions

- Classify as `characterization` because the module carries no accepted citation, which is the condition the plan's classification rule names for observed-behavior modules.

## Alternatives considered

- `N/A: one-line classification change; the plan names the marker.`

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_index_internal_failures.py`

### Procedure
1. Add `pytestmark = pytest.mark.characterization` after the module-level import block.
2. Leave the docstring, the assertions, and the fixtures as they are.

### Method

- Applied through `tools/apply_test_taxonomy_markers.py` from the batch records JSON array; the marker line is the only change the tool makes to the module.
- The marker is placed after the import block, not in the docstring, so the module docstring stays the place a future citation clause would be written.

### Details

- Records record: `{"path": "tests/mcp_servers/mdq/test_mdq_index_internal_failures.py", "pytestmark": "characterization", "add_import": false}`.
- Preflight verification (2026-11-30): the record's `add_import` value was `False`, which is not JSON, so it is written as `false`; the value agrees with the module, which imports pytest at line 22 at current HEAD.

## Compatibility considerations

- `N/A: test-only change.`
- After classification the CI report step groups this module under `characterization` (`AC-6`), so a failure here does not exit non-zero on its own.

## Security considerations

- `N/A: test-only change.`

## Rollback considerations

- `N/A: revert the commit.`

## Validation plan

- `uv run python tools/check_test_taxonomy.py` — no finding for this module (`AC-3`)
- `uv run pytest tests/mcp_servers/mdq/test_mdq_index_internal_failures.py`
- Full sequence per `rules/toolchain.md`, run once at the end of the `mdq-taxonomy-gate` release unit.

## Completion criteria

- The module carries exactly one taxonomy marker, `characterization` (`AC-3`).

## Out of Scope

- The classified-area addition (`tools/check_test_taxonomy.py`, row 05).
- `tools/apply_test_taxonomy_markers.py` itself, which is not a plan target.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261130-165817 | 20261130-165817 | Plan Phase 4 cycle (tools/apply_phase4_cycle.py): written; tests/mcp_servers/mdq/test_mdq_index_internal_failures.py:  10 passed, 1 warning in 0.75s ; the gate sequence is run once at the mdq-taxonomy-gate release-unit boundary |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261130-165817 | 20261130-165817 | Plan Phase 4 cycle (tools/apply_phase4_cycle.py): written; tests/mcp_servers/mdq/test_mdq_index_internal_failures.py:  10 passed, 1 warning in 0.75s ; the gate sequence is run once at the mdq-taxonomy-gate release-unit boundary |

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
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_index_internal_failures.py`
