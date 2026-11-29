# Implementation Procedure — tests/mcp_servers/mdq/test_mdq_schema_identity.py

## Goal

Pin that the canonical identity is stable across formatting, changes only when the canonical shape
changes, and reaches the execution snapshot as a component (REQ-003, REQ-004, AC-3).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-003 (identity from the single canonical DDL source), REQ-004 (snapshot component).
Acceptance criterion: AC-3.

## Assumptions
- Full form: this is a new test file that defines the identity-stability design, so it is not a
  companion of row 1 or row 19.
- The identity is read from `scripts/shared/mdq_schema.py` (new) (row 19); this document does not
  implement it.
- The snapshot side is asserted through `COMPONENT_KEYS` and `mismatching_components` in
  `scripts/shared/execution_snapshot.py` (row 3), whose own pins live in
  `tests/shared/test_execution_snapshot.py` (row 10, companion of row 3).

## Design decisions
- Formatting stability is asserted by comparing the identity of the canonical text with a
  whitespace-and-comment variant of the same statements, so the hash is a shape identity, not a text
  fingerprint.
- The change case adds one column to a copy of the canonical statements and asserts the identity
  differs, which is the condition AC-2 states. The trigger bodies are covered by the same mechanism: one
  body is changed and the identity moves, which is row 19's statement that the identity covers the
  trigger definitions as well as the tables.
- The snapshot cases here cover what row 10's existing pins do not: a formatting-only difference leaves
  the snapshot equal, and a shape change flags only `mdq_schema`. The component set itself is pinned by
  `tests/shared/test_execution_snapshot.py`, so it is not re-pinned here.

## Alternatives considered
- Assert the identity against a fixed expected hash: rejected, because the canonical shape changes with
  the mdqmcp004 plan, so a literal hash would be a stale pin.

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_schema_identity.py` (new)

### Procedure
- Add the formatting case: the identity of the canonical statements equals the identity of a
  whitespace, comment, and line-break variant of the same statements.
- Add the change case: a copy of the canonical statements with one added column produces a different
  identity.
- Add the snapshot case: the snapshot component named `mdq_schema` (new) carries the identity, and
  `mismatching_components` names it when the identity changes. The builder is called with the test's own
  scratch paths through its keyword seams, so no production config directory or database path is read.

### Method
- The identity is a module-level constant, not a callable, so the cases read `mdq_schema.mdq_schema_id`
  and apply the same normalization (`normalize_ddl` plus `hashlib.sha256`) to the variants. One case
  asserts that this path reproduces the constant, which ties the variant computation to the pinned value
  rather than to a second implementation. The mdq layer is not imported, so the pin covers the single
  source the Plan names.

### Details
- The identity is a 64-character hex string, consistent with the other hash components.

## Compatibility considerations
- N/A: new test file; the pinned component set is updated by row 10's own document.

## Security considerations
- N/A: the identity is a hash of DDL text.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_schema_identity.py tests/shared/test_execution_snapshot.py`
- `uv run python tools/run_validation_gates.py`, then `uv run pytest`.

## Completion criteria
- Formatting differences do not change the identity, a shape change does, and the snapshot component
  changes with it (AC-2, AC-3).

## Out of Scope
- The identity computation itself (row 19); the health publication (row 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-140220 | 20261129-140220 | Phase 3 Method corrected before implementing: the identity is a module-level constant (`shared/mdq_schema.py:116`), not a callable, so the cases read `mdq_schema.mdq_schema_id` and apply the same normalization to variants through `normalize_ddl` + `hashlib.sha256`; one case asserts that path reproduces the constant, so the variant computation is tied to the pinned value instead of a second implementation. Test Classification: no taxonomy marker and outside CLASSIFIED_AREAS, so the taxonomy gate does not apply. This file also delivers the tests plan row 19 deferred to it (row 19's step 2 is N/A). |
| 2 | Add or update tests per Validation plan | Completed | 20261129-140220 | 20261129-140220 | This document is the test row 8 tests: the canonical-text path, the 64-character hex shape, the formatting variant (whitespace, comment, line-break) keeping the identity, one added column changing it, one trigger body changing it, the `mdq_schema` component carrying the identity, the formatting-only difference leaving the snapshot equal, and the shape change flagging only `mdq_schema`. The snapshot cases cover what row 10's existing pins do not; the component set is not re-pinned because `tests/shared/test_execution_snapshot.py` already asserts it (line 108, the plan's evidence citation for row 8 says 103). Snapshots are built through the keyword seams with the test's own scratch paths, so no production config directory or database path is read. The plan's wording for this row conflicts with row 19's implementation (function vs constant); the constant is what exists, so the procedure text was corrected. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-140220 | 20261129-140220 | Targeted run: 8 passed here plus 34 in tests/shared/test_execution_snapshot.py (42 passed). ruff check and format clean. Fast gates pass (base master); module size under the 24576 B cap; docstrings pass; taxonomy pass; lint-imports all six contracts KEPT; mypy clean (484 files). This document carries no line-number citations, so the citation-drift dry-run reports no findings for it. Full-suite pass deferred to the batch end per plan batch mode. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: the snapshot component is documented by row 18 N/A: docs task-scope mapping handled by the plan's doc procedure (row 18). |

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
- **Requirement ID**: REQ-003 (canonical identity from the single DDL source), REQ-004 (snapshot
  component)
- **Source issue**: `issues/20261119-142128_mdqmcp006_mdq-fts5-schema-identity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-172305_mdqmcp006_mdq-fts5-schema-identity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-003946
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_schema_identity.py`