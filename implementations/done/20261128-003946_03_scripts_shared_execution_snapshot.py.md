# Implementation Procedure — scripts/shared/execution_snapshot.py

## Goal

Add the mdq schema identity as an execution-snapshot component so replay equality can see an mdq
schema change (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-004 (the snapshot gains the mdq identity). Acceptance criterion: AC-3.

## Assumptions
- Full form: this is a shared-module contract change; snapshot equality consumers read the component
  map, so the component set is a public contract.
- The identity is read from `scripts/shared/mdq_schema.py` (new), which keeps `shared` a leaf; no
  sqlite3 connection is opened here (the shared boundary rule stated at lines 13-15).
- `mdq.sqlite` is not added to `_DB_PATH_KEYS` (lines 57-66): the component value comes from the
  canonical text, not from the file header, so there is no path to resolve.
- No consumer asserts a fixed component count; the pinned component set is the companion test.

## Design decisions
- The component key is `mdq_schema` (new) and its value is the identity hash, matching the existing
  `dedup` component pattern of a read-only identity lookup.
- The value is never `absent` for a configured build: the canonical text is always available, so the
  component is always present, unlike the header-based `schema_versions`.

## Alternatives considered
- Read the identity from the live database header: rejected, because ADR-008 forbids version
  stamping and the shared boundary rule forbids opening a connection in this layer.

## Implementation
### Target file
`scripts/shared/execution_snapshot.py`

### Procedure
- Add `mdq_schema` (new) to `COMPONENT_KEYS` (lines 44-50).
- Add `_mdq_component` (new) that returns the identity from `scripts/shared/mdq_schema.py` (new) and
  is called by `build_execution_snapshot` (line 169).
- Extend the module docstring component list (lines 7-21) with the new component.

### Method
- The helper performs no config discovery and no store open, consistent with `_dedup_component`
  (line 146); a failure to read the canonical text yields `absent` rather than raising, because every
  reader here is tolerant and never raises.

### Details
- `mismatching_components` (line 211) names the new component automatically, so an audit row can
  distinguish an mdq schema change from a config-only change (AC-3).
- Positions after the change: `COMPONENT_KEYS` 49-56, the new `_mdq_component` 175,
  `build_execution_snapshot` 187, `mismatching_components` 230, the docstring component list 7-28.

### Companion test files
- `tests/shared/test_execution_snapshot.py`
  - Procedure: the component-set assertion at line 103 gains `mdq_schema` (new); add a case that
    changes the canonical DDL text and shows the component value and the mismatch naming change.
    Delivered: `test_mdq_component_carries_the_canonical_identity` (132) and
    `test_canonical_shape_change_flags_only_mdq_schema` (196); the assertion is at 108 after the import
    lines shifted.
  - Validation: `uv run pytest tests/shared/test_execution_snapshot.py` — the mdq identity is a named
    component and equality changes when the identity changes.

## Compatibility considerations
- Consumers are the companion test and the audit writers that name mismatching components; existing
  audit rows recorded before the change carry five components, so a comparison against a new snapshot
  reports the mdq component as added — the intended behavior (Plan Risk).
- Finding during implementation: the blast radius is wider than "no consumer asserts the component set
  shape". `snapshots_equal()` requires every `COMPONENT_KEYS` entry to be present on both sides, so the
  five test modules that hardcode the component map as a fixture literal (`tests/shared/test_mcp_dedup.py`,
  `tests/shared/test_mcp_dedup_metrics.py`, `tests/integration/test_call_state_crash_injection_across_processes.py`,
  `tests/integration/test_call_state_matrix_across_processes.py`, `tests/mcp_servers/test_health_response.py`)
  stopped matching and gained `"mdq_schema"` in the same commit. The plan's claim holds for shape
  assertions, not for the fixture literals.
- The companion module stays `characterization` in `tools/test_taxonomy_baseline.txt:196`: the added cases
  are new behavior, but reclassifying the module would require removing the baseline entry, which this
  row does not decide.

## Security considerations
- N/A: the component value is a hash of canonical DDL text; no path, secret, or row content is
  published.

## Rollback considerations
- Reverting removes the component; snapshots built while it was present cannot be compared with
  snapshots built after the revert, so rollback is a code revert only.

## Validation plan
- `uv run pytest tests/shared/test_execution_snapshot.py`
- `uv run lint-imports` — `shared-is-leaf` stays KEPT.
- `uv run python tools/run_validation_gates.py`, then `uv run pytest`.

## Completion criteria
- The snapshot map contains the mdq component and its value changes only when the canonical shape
  changes (AC-3).

## Out of Scope
- The canonical DDL text and the hash computation (row 19); the health publication of the identity
  (row 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-125231 | 20261129-125231 | Phase 3 Phase 3 Implemented as written. `mdq_schema` added to COMPONENT_KEYS, `_mdq_component` added and called by build_execution_snapshot, docstring component list extended. Citations verified against the pre-implementation file (13-15, 44-50, 169, 7-21, 146, 211 all correct); post-implementation positions recorded in Details (49-56, 175, 187, 230). The helper returns the shared constant directly, so no monkeypatch seam is needed for the identity value; the companion test uses monkeypatch only to show the mismatch naming. |
| 2 | Add or update tests per Validation plan | Completed | 20261129-125231 | 20261129-125231 | Companion `tests/shared/test_execution_snapshot.py` Companion test: component-set assertion gains mdq_schema (now line 108); two cases added — test_mdq_component_carries_the_canonical_identity (132) and test_canonical_shape_change_flags_only_mdq_schema (196). Test Classification: the added cases assert new behavior (AC-3), while the module remains `characterization` through tools/test_taxonomy_baseline.txt:196; reclassification would require removing the baseline entry, which this row does not decide. Blast radius beyond the plan's claim: 5 test modules hardcode the component map as a fixture literal and snapshots_equal requires every COMPONENT_KEYS entry present, so each literal gained "mdq_schema" — recorded in Compatibility considerations. tests/shared/test_execution_snapshot.py 34 passed; combined run with the fixture files 425 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-125231 | 20261129-125231 | `uv run lint-imports` included Fast gates pass (run_validation_gates: module size, docstrings, test taxonomy, docs gates, ruff format/check), mypy clean, `lint-imports` reports `shared-is-leaf` KEPT. Integration files touched by the fixture update: 16 failures are pre-existing and unrelated (`TypeError: ToolCallState.__init__() missing 1 required positional argument: 'args_hash'` in the test helper), 6 passed; these files are excluded from the default run by the integration marker. Full-suite pass deferred to the batch end per plan batch mode. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` (row 18) N/A: docs task-scope mapping handled by the plan's doc procedure (row 18, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`), which corrects the count statement at line 159 to six and names the component in the same sentence. |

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
- **Requirement ID**: REQ-004 (execution snapshots include the mdq schema identity)
- **Source issue**: `issues/20261119-142128_mdqmcp006_mdq-fts5-schema-identity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-172305_mdqmcp006_mdq-fts5-schema-identity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-003946
- **Related target files**: `scripts/shared/execution_snapshot.py`, `tests/shared/test_execution_snapshot.py`