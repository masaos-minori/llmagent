## Goal

Single-source the synthetic `global:write` scope in `scripts/agent/tool_scheduler.py`: delete the
duplicate `_GLOBAL_WRITE_SCOPE` (REQ-001), import the shared `_FALLBACK_WRITE_SCOPE` and use it at
the two use sites (REQ-002), and update or remove the acknowledging comment block (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/tool_scheduler.py` is modified by this document. No test file changes; the
  existing scheduler tests are verification only.

## Assumptions

- No test imports either constant (Plan evidence), so the change is behavior-neutral: both
  constants are the same value `"global:write"`.

## Design decisions

- Import `_FALLBACK_WRITE_SCOPE` by extending the existing `from shared.resource_scope import
  _scopes_conflict` line at line 37 — the import-layer contract already permits this edge.
- Replace the acknowledging comment block (lines 42-47) with a one-line note that the fallback
  comes from `shared.resource_scope`; the rationale for the fallback itself stays in the shared
  module.

## Alternatives considered

N/A: the Plan's REQ-001 fixes the approach (import the shared constant).

## Implementation
### Target file
`scripts/agent/tool_scheduler.py`

### Procedure
1. Delete the `_GLOBAL_WRITE_SCOPE` definition at line 48 and the comment block at lines 42-47;
   add a one-line comment naming the shared source.
2. Extend the existing import at line 37 to `from shared.resource_scope import _FALLBACK_WRITE_SCOPE, _scopes_conflict`.
3. Replace the use sites: `_effective_scopes` (line 121) and `_classify_conflict_reason` (line 134)
   use `_FALLBACK_WRITE_SCOPE`.

### Method
Deletion plus two single-identifier replacements; behavior identical (same literal value).

### Details

- The docstring of `_effective_scopes` mentions `see _GLOBAL_WRITE_SCOPE` (line 118); update it to
  reference `_FALLBACK_WRITE_SCOPE` instead.

## Compatibility considerations

N/A: same constant value; no test pins either name (Plan evidence).

## Security considerations

N/A: no trust boundary change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Tests (unchanged files, impact check): `uv run pytest tests/agent/test_tool_scheduler.py
  tests/agent/test_tool_scheduler_serialization.py tests/shared/test_resource_scope.py`.
- Gates: `uv run python tools/run_validation_gates.py`; import-layer contract `uv run
  lint-imports` (plan baseline: 10 kept, 0 broken); diff coverage per `rules/toolchain.md`
  section 7 threshold 90 when the change lands.

## Completion criteria

- `scripts/agent/tool_scheduler.py` contains no `_GLOBAL_WRITE_SCOPE`; both use sites resolve
  through the shared constant; the targeted test files pass unchanged.

## Out of Scope

- The fallback behavior itself and the conflict-graph algorithm (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) including the targeted test files | Completed | — | — | End-of-batch run: filtered full suite 20204 passed/1 skipped incl. the three targeted test files; diff-cover 100%. Fast gates pass; import contract 10 kept/0 broken; vulture clean. Step 5/6 N/A: no task-scope mapping for scripts/agent/tool_scheduler.py in docs/00_index.md. |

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
- **Requirement ID**: `REQ-001` (delete duplicate constant), `REQ-002` (use shared constant at use sites), `REQ-003` (comment block update)
- **Source issue**: issues/20261219-215123_mcpcallrev003_duplicate-write-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-235939_mcpcallrev003_duplicate-write-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-080345
- **Related target files**: `scripts/agent/tool_scheduler.py`
