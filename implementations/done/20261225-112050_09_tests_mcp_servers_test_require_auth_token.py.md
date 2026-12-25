## Goal

- Satisfy REQ-004: add `@pytest.mark.repo_scan` to `test_every_server_routes_through_shared_enforcement_point` so every marked
  def joins the marked selection, leaves the documented filtered full-suite run,
  and obeys the boundary the Plan writes in `rules/toolchain.md` (REQ-001).

## Scope
**Release unit**: marker-boundary set

## Assumptions

- The Plan's boundary (Implementation Intent; UNK-01 recommended option, accepted
  per memo) is the owner-approved rule; this row's def(s) satisfy inclusion
  clause (a) and no exclusion clause.
- The module already imports pytest (`import pytest` present), so the  decorator needs no import edit.
- Decorator placement follows the Plan Design: per collected test def, never a
  module `pytestmark`, because the module keeps permanently unmarked defs.

## Design decisions

- The decorator changes selection only: no assertion, fixture, def body, or
  `-m` filter string is edited, and no new pinning test is added (the Plan
  defers enforcement to the UNK-04 follow-up Issue).
- CI runs every test unfiltered (`.github/workflows/ci.yml:95`), so the marked
  def loses no CI coverage; it stays locally runnable via `-m repo_scan` or a
  direct path selection.

## Alternatives considered

- Module-level `pytestmark`: rejected — it would mark defs the boundary
  rejects; it is legal only where every def qualifies
  (`tests/mcp_servers/mdq/test_mdq_rag_boundary.py:34` precedent), which is not
  this module.

## Implementation
### Target file
`tests/mcp_servers/test_require_auth_token.py`

### Procedure
1. No import edit: the module already has `import pytest`, so the
   decorator resolves without a new import.
1. Add `@pytest.mark.repo_scan` directly above the `@pytest.mark.parametrize` decorator line above `def test_every_server_routes_through_shared_enforcement_point`
   (def at `:179-180`).
2. Make no other edit: the def body, assertions, and fixtures stay unchanged.

### Method
Edit-only; the selection contract in Validation plan, not a new assertion, is
the evidence.

### Details
- The `@pytest.mark.parametrize` at `:179` evaluates `glob.glob(_SERVER_SOURCE_GLOB)` on the live tree during collection, so the module reads the live repository for its 10 tests; the mark decorator stacks with it (decorator order does not affect selection) and moves all 10 with it.
- Place `@pytest.mark.repo_scan` directly above the `@pytest.mark.parametrize` line so both decorators read as one pair on the def.

## Compatibility considerations
- `deploy/deploy.sh:204-209` rsyncs `tests/`, so the decorated module reaches
  `/opt/llm/` as a file on the next deploy; no redeploy or restart is part of
  this Plan.

## Security considerations
N/A: test-selection metadata only; no runtime, input-handling, or path change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/test_require_auth_token.py -m repo_scan --collect-only -q` collects
  10 tests — the marked selection contains
  this def.
- `uv run pytest tests/mcp_servers/test_require_auth_token.py -q` passes — the module's tests are unchanged and
  still green.
- The Phase 9 suite totals (79 marked; 20466 filtered of 20664) are
  recorded in the change summary; this row contributes 10 tests (one parametrized def); the module's marked-selection contribution goes 0 to 10 and its filtered-run contribution 10 to 0.

## Completion criteria
- The marked def(s) carry the decorator and the module diff shows only the
  decorator line(s) — nothing else in the module changed.
- The def's nodeid appears in `uv run pytest tests/ -m repo_scan --collect-only
  -q` and no longer in the documented filtered selection.

## Out of Scope
- Marking any other def in this module; editing def bodies, assertions, or
  fixtures; changing any `-m` filter string; touching `scripts/` or `tools/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the decorator edit (and import when listed) per Implementation > Procedure | Completed | 20261225-120315 | 20261225-120326 | Files: tests/mcp_servers/test_require_auth_token.py 1 decorator line(s) inserted per Procedure |
| 2 | Run the Validation plan checks for this row | Completed | 20261225-120326 | 20261225-120326 | Targeted: 28 passed, 1 warning in 6.67s; marked collect: 10/28 tests collected (18 deselected) in 0.11s; ruff check clean |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261224-111432_taudit001_repo-scan-marker-normalization.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-154209_taudit001_repo-scan-marker-normalization.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-112050
- **Related target files**: `tests/mcp_servers/test_require_auth_token.py`
