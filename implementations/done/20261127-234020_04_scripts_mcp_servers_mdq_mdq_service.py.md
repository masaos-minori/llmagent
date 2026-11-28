# Implementation Procedure — scripts/mcp_servers/mdq/mdq_service.py

## Goal

Outline inspects the filesystem and reports the shared stale state, and the stale count is computed
from the state set (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirement: REQ-004 (outline reports the shared state). Acceptance criterion: AC-3.

## Assumptions
- Full form: this row changes the outline read path's public output.
- The state vocabulary and the state function come from seq 03; this document uses them and does
  not redefine them.
- `tests/mcp_servers/mdq/test_mdq_outline_stale_helper.py` is this row's companion.

## Design decisions
- `_check_stale_document()` (line 240, not 237 as first written) becomes the filesystem-aware state
  reader: it stats the path and calls `classify_stale_state()` (new) instead of comparing stored
  columns only, and returns the state name.
- The stale count in `stats()` (line 352, not 343 as first written) counts documents in the stale
  state through the redesigned `STALE_SQL_CONDITION`, so health and outline read the same
  definition. Verified during execution: `stats()` already uses `STALE_SQL_CONDITION` unchanged,
  so this row needs no code change there; the redesign in seq 03 is what makes the count agree.

## Alternatives considered
- Keep the stored-columns comparison and add a filesystem check only for the missing state:
  rejected, because REQ-004 requires one shared definition, not two readers.

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_service.py`

### Procedure
- In `_check_stale_document()` (line 240), replace the stored-columns comparison at line 252
  (249 as first written) with the state function plus a `stat()` of the path; a path that no
  longer exists is the missing state.
- Keep `outline()` (line 183, not 180 as first written) as the caller; the returned warning carries
  the state name, and `fresh` returns nothing so the outline output shape is unchanged for a file
  the stored row still describes.

### Method
- The filesystem read is done once per outline call, on the path already resolved by the
  allowlist check; no additional database query is added.

### Details
- The plan's line 249 citation is the `is_stale()` call inside `_check_stale_document()`, which
  `outline()` calls (the call is at line 252 at verification time); the guard that returned nothing
  when the document row is absent becomes the inconsistent-state branch through the state function.
- Recorded during execution: `outline()` raises `MdqNotFoundError` for a path that does not exist
  before it reaches the helper, so the missing state is reachable through the helper, not through
  `outline()`; the companion test reads it through the helper with the same connection.

### Companion test files
- `tests/mcp_servers/mdq/test_mdq_outline_stale_helper.py`
  - Procedure: orphan chunks without a document row become the explicit inconsistent state, and a
    deleted file becomes the missing state; the existing pre-FK orphan guard (fixture block at
    lines 49-58, cited as 49-51) keeps its fixture and gains the state assertion. Add the fresh
    case so the None return that keeps the response shape is also pinned.
  - Validation: `uv run pytest tests/mcp_servers/mdq/test_mdq_outline_stale_helper.py` — the two
    states are explicit in the response.
  - Recorded during execution: the wording change also reaches
    `tests/mcp_servers/mdq/test_mdq_stale_detection.py`, whose two outline tests asserted the
    former sentence; they now assert the state name, and the stale case moves the timestamp on disk
    because the reader is filesystem-aware. That file is seq 03's companion, so the edit is
    fallout of this row's wording change.

## Compatibility considerations
- `OutlineResponse.stale_warning` wording changes to the state name; the Plan records the response
  shape as additive, so existing consumers that only check for a warning keep working.

## Security considerations
- N/A: the path is already allowlist-checked before the stat call.

## Rollback considerations
- N/A: revert the commit; the state function it calls belongs to seq 03.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_outline_stale_helper.py`
- `uv run python tools/run_validation_gates.py`, then `uv run pytest`.

## Completion criteria
- The missing and inconsistent states are explicit in the outline output (AC-3), and the stale
  count comes from the same definition health uses.

## Out of Scope
- Health reporting (seq 05); the state-set definition itself (seq 03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261128-194244 | 20261128-194244 | files: scripts/mcp_servers/mdq/mdq_service.py. _check_stale_document() returns the state name from classify_stale_state() with one stat() of the allowlist-checked path; fresh returns None so the outline output shape is unchanged. The former sentence wording is gone from the repository (grep for 'modified since last indexing' returns nothing). stats() needed no change: it already reads STALE_SQL_CONDITION, which seq 03 redesigned. Citations corrected: 237->240, 249->252, 343->352, 180->183. |
| 2 | Add or update tests per Validation plan | Completed | 20261128-194244 | 20261128-194244 | Companion `tests/mcp_servers/mdq/test_mdq_outline_stale_helper.py` companion tests/mcp_servers/mdq/test_mdq_outline_stale_helper.py: the orphan fixture keeps its shape and asserts the inconsistent state; added the missing state through the helper (outline() raises MdqNotFoundError for a nonexistent path) and the fresh case that pins the None return. 3 passed. Cross-file fallout: the two outline tests in seq 03's companion asserted the former sentence and now assert the state name; the stale case moves the timestamp on disk because the reader is filesystem-aware. Together 20 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261128-215038 | 20261128-215038 | gates Pass on changed files; ruff format/check clean; mypy --no-namespace-packages scripts/ tests/eventbus tools Success on 638 files; lint-imports 6 kept; bandit clean on the changed module (the B608 warnings are the pre-existing nosec annotations); check_module_size, check_test_taxonomy, check_mock_patch_targets, generate_reference_table --check, check_docstrings Pass; run_validation_gates.py fast mode all Pass. Targeted run tests/mcp_servers/mdq: 7 failed / 535 passed, all 7 fixture-driven in seq 11 (2) and seq 15 (5); baseline at HEAD was 521 passed. stale_detector on this procedure: not stale. End-of-batch run, once per plan batch: full suite 16463 passed / 4 skipped / 0 failed; diff coverage 100% over the 78 changed lines against master (coverage xml, diff-cover --fail-under=90), and the module-size gate is clean after the approved Path C split. The result recorded above is the per-cycle targeted part of Step 4. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261128-194244 | 20261128-194244 | `docs/22_mcp/mcp_04_04_mdq.md` (seq 18) N/A: docs are seq 18 (docs/22_mcp/mcp_04_04_mdq.md) scope; no doc edited in this cycle. The stale-warning wording in the doc is seq 18's responsibility. |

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
- **Requirement ID**: REQ-004 (outline reports the shared stale state)
- **Source issue**: `issues/20261119-142126_mdqmcp004_mdq-file-identity-stale.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-170412_mdqmcp004_mdq-file-identity-stale.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261127-234020
- **Related target files**: `scripts/mcp_servers/mdq/mdq_service.py`, `tests/mcp_servers/mdq/test_mdq_outline_stale_helper.py`