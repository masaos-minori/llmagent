## Goal

Carry out the frozen row 107 change on `tests/tools/test_removed_memory_surface_scan.py` (Create): New removed-name repository scan that asserts absence of the retired names outside historical records, replacing the fence test's presence assertion.

## Scope
**Release unit**: single atomic cutover

Phase 9 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 107): Create. Requirement: REQ-009 (test consistency with amem001's classification); REQ-010 (startup and shutdown without a JSONL directory). Acceptance criterion: AC-09, AC-10.

## Assumptions

- Verified at the current source: Step 3 deviation: the issue's Testing Expectations name a removed-name repository scan, and no such test exists in `tests/`; the fence test asserts presence only and cannot be INV-22 Agent-half evidence.
- The cutover gate is a prerequisite, not a permission: INV-20 is `Not verified` and INV-21, INV-22 (Agent half) are `Partial`, so the caller-rewiring rows of this Plan are in scope and the gate is satisfied by the implementation cycle.
- UNK-01: the disposition of the persisted production JSONL file `/opt/llm/memory/memories.jsonl` is an owner decision before implementation; this row writes the scan only. UNK-06: confirm whether the scan test needs a `rules/tool-gates.md` row.

## Design decisions

- Absence assertion over the fence test's scan roots, excluding historical records, so the scan stays the only removed-name evidence after the fence test is deleted.

## Alternatives considered

Keep the fence test's presence assertion: rejected, because a presence assertion cannot become the INV-22 Agent-half evidence the plan needs after the layers are deleted.

## Implementation
### Target file
`tests/tools/test_removed_memory_surface_scan.py` (new)

### Procedure
- New removed-name repository scan that asserts absence of the retired names outside historical records, replacing the fence test's presence assertion.
- Write the scan over the fence test's scan roots, asserting absence of the retired names outside historical records.

### Method
One test module that walks the scan roots and asserts each retired name is absent; historical records such as this plan and the archived amem001 map are excluded.

### Details
- Plan evidence (revalidated at HEAD): Step 3 deviation: the issue's Testing Expectations name a removed-name repository scan, and no such test exists in `tests/`; the fence test asserts presence only and cannot be INV-22 Agent-half evidence.
- Related Tests (frozen row 107): `tests/tools/test_removed_memory_surface_scan.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

The redaction path in `scripts/agent/memory/snippet_filter.py` is retained unchanged; the absence scan keeps a partial reintroduction failing CI.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/tools/test_removed_memory_surface_scan.py`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/tools/test_removed_memory_surface_scan.py` contains no reference to the retired names this row is responsible for, and AC-09, AC-10 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The scan roots do not include `docs/`, which amem009 owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the test named in Implementation > Target file | Pending | — | — |  |
| 2 | Run the new scan and confirm it fails on a reintroduced retired name | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-009 (test consistency with amem001's classification); REQ-010 (startup and shutdown without a JSONL directory)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/tools/test_removed_memory_surface_scan.py`
