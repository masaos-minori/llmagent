## Goal
Complete the single-source criterion of the landed mcpcallrev003 in the debug bucket label: `_dag_bucket_label` reads the fallback scope from `shared.resource_scope` instead of a hardcoded `"global:write"` (REQ-001; REQ-002, output byte-identical; REQ-003, no behavior change).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- UNK-01 proceeds with the Plan's recommendation: import the private `_FALLBACK_WRITE_SCOPE` the way `scripts/agent/tool_scheduler.py:37` does; the public-alias route stays with the owner.
- The constant equals the string the existing pin asserts (`scripts/shared/resource_scope.py:71`), so the label text does not change.
- Considered at Plan Step 3a and not chosen: reusing `_effective_scopes` from `agent.tool_scheduler`; it widens the change beyond the Issue's one-literal scope.
- `scripts/shared/resource_scope.py` imports only from `shared/`, so the new `agent.tool_run_recorder -> shared.resource_scope` edge creates no cycle and matches the existing agent to shared direction.

## Design decisions
- One import line and one substitution; the surrounding branch logic (`requires_serial`, `resource_scopes or is_write`) is untouched.

## Alternatives considered
- A public alias of the fallback constant in `shared.resource_scope` (UNK-01 override): needs a change to a second file and an owner decision on the private-name question; not chosen.

## Implementation
### Target file
`scripts/agent/tool_run_recorder.py`

### Procedure
- Add `from shared.resource_scope import _FALLBACK_WRITE_SCOPE` between the existing `shared.json_utils` and `shared.tool_spec` imports.
- In `_dag_bucket_label` change `scopes = spec.resource_scopes or ("global:write",)` to `scopes = spec.resource_scopes or (_FALLBACK_WRITE_SCOPE,)`.

### Method
- Two edits in one file; locate the line by its text (`scripts/agent/tool_run_recorder.py:67` at pass time).

### Details
- `rg "global:write" scripts/agent/tool_run_recorder.py` must return nothing afterwards.
- The pin `tests/agent/test_tool_runner.py:2382` (`"DAG_BUCKET: delete_file → resource_scope:global:write"`) stays unedited; `tests/agent/test_tool_run_recorder.py` has no label pin.

## Compatibility considerations
N/A: the label text is byte-identical; no signature or public API changes.

## Security considerations
N/A: no input, path, or trust boundary changes; debug output only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_tool_runner.py tests/agent/test_tool_run_recorder.py -q` (the label coverage lives in the former).
- `uv run ruff check scripts/agent/tool_run_recorder.py`, `PYTHONPATH=scripts uv run lint-imports`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md` section 7 (the bucket-label test executes both changed lines).

## Completion criteria
- No `global:write` literal remains in `scripts/agent/tool_run_recorder.py` (AC-1); both test modules pass without edit (AC-2); `lint-imports` reports no new violation and scheduling behavior is unchanged (AC-3).

## Out of Scope
- Making `_FALLBACK_WRITE_SCOPE` public, `scripts/agent/tool_scheduler.py`, tests, and docs.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the `("global:write",)` literal in `_dag_bucket_label` with the shared fallback constant and add the import | Completed | 20261222-215804 | 20261222-215804 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |
| 2 | Run the validation sequence (`rules/toolchain.md`): targeted pytest, ruff, mypy, lint-imports, fast gates, diff-cover | Completed | 20261222-215804 | 20261222-215804 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |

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
- **Requirement ID**: `REQ-001` (no `global:write` literal), `REQ-002` (label output identical), `REQ-003` (no behavior or import-layer change)
- **Source issue**: issues/20261221-025654_mcpcallrev006_write-scope-label-literal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-112709_mcpcallrev006_write-scope-label-literal.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-172031
- **Related target files**: `scripts/agent/tool_run_recorder.py`
