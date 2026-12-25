## Goal

- Satisfy REQ-005: add `@pytest.mark.repo_scan` to `test_current_docs_have_no_benign_false_positives` so every marked
  def joins the marked selection, leaves the documented filtered full-suite run,
  and obeys the boundary the Plan writes in `rules/toolchain.md` (REQ-001).

## Scope
**Release unit**: marker-boundary set

## Assumptions

- The Plan's boundary (Implementation Intent; UNK-01 recommended option, accepted
  per memo) is the owner-approved rule; this row's def(s) satisfy inclusion
  clause (b) and no exclusion clause.
- The module has no pytest reference today, so the procedure adds the
  import statement `import pytest` (new) — a new line, not an extension
  of an existing import (import-shape checked at generation time).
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
`tests/tools/test_check_canonical_document_prose.py`

### Procedure
1. Add the import statement `import pytest` (new) after the stdlib import
   block and before the first-party imports; the module has no pytest
   reference today (checked with `rg -n pytest tests/tools/test_check_canonical_document_prose.py` before editing).
2. Add `@pytest.mark.repo_scan` directly above the `def test_current_docs_have_no_benign_false_positives` line
   (def at `:337`).
3. Leave the five `load_registry()` defs (`:57`, `:66`, `:73`, `:80`, `:86`) unmarked: they read the single registry file as input data against synthetic claims, an exclusion clause. No other edit.

### Method
Edit-only; the selection contract in Validation plan, not a new assertion, is
the evidence.

### Details
- The def runs the checker over `Path("docs")`, a live repository root, and asserts no benign false positives — a checker call with no fixture-supplied root.

## Compatibility considerations
- `deploy/deploy.sh:204-209` rsyncs `tests/`, so the decorated module reaches
  `/opt/llm/` as a file on the next deploy; no redeploy or restart is part of
  this Plan.

## Security considerations
N/A: test-selection metadata only; no runtime, input-handling, or path change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_canonical_document_prose.py -m repo_scan --collect-only -q` collects
  1 test — the marked selection contains
  this def.
- `uv run pytest tests/tools/test_check_canonical_document_prose.py -q` passes — the module's tests are unchanged and
  still green.
- The Phase 9 suite totals (79 marked; 20466 filtered of 20664) are
  recorded in the change summary; this row contributes 1 test.

## Completion criteria
- The marked def(s) carry the decorator and the module diff shows only the
  decorator line(s), plus the new `import pytest` line — nothing else in the module changed.
- The def's nodeid appears in `uv run pytest tests/ -m repo_scan --collect-only
  -q` and no longer in the documented filtered selection.

## Out of Scope
- Marking any other def in this module; editing def bodies, assertions, or
  fixtures; changing any `-m` filter string; touching `scripts/` or `tools/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the decorator edit (and import when listed) per Implementation > Procedure | Completed | 20261225-120331 | 20261225-120335 | Files: tests/tools/test_check_canonical_document_prose.py 1 decorator line(s) inserted per Procedure |
| 2 | Run the Validation plan checks for this row | Completed | 20261225-120335 | 20261225-120335 | Targeted: 24 passed in 0.46s; marked collect: 1/24 tests collected (23 deselected) in 0.11s; ruff check clean |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/20261224-111432_taudit001_repo-scan-marker-normalization.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-154209_taudit001_repo-scan-marker-normalization.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-112050
- **Related target files**: `tests/tools/test_check_canonical_document_prose.py`
