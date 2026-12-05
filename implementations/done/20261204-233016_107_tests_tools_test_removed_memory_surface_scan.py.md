## Goal

Carry out the frozen row 107 change on `tests/tools/test_removed_memory_surface_scan.py` (Create): New removed-name repository scan that asserts absence of the retired names outside historical records, replacing the fence test's presence assertion.

## Scope
**Release unit**: single atomic cutover

Phase 9 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 107): Create. Requirement: REQ-009 (test consistency with amem001's classification); REQ-010 (startup and shutdown without a JSONL directory). Acceptance criterion: AC-09, AC-10.

## Assumptions

- Verified at the current source: Step 3 deviation: the issue's Testing Expectations name a removed-name repository scan, and no such test exists in `tests/`; the fence test asserts presence only and cannot be INV-22 Agent-half evidence.
- The cutover gate is a prerequisite, not a permission: INV-20 is `Not verified` and INV-21, INV-22 (Agent half) are `Partial`, so the caller-rewiring rows of this Plan are in scope and the gate is satisfied by the implementation cycle.
- UNK-01: the disposition of the persisted production JSONL file `/opt/llm/memory/memories.jsonl` is an owner decision before implementation; this row writes the scan only. UNK-06: confirm whether the scan test needs a `rules/tool-gates.md` row.
- UNK-06 resolved at implementation: no row is needed. `rules/tool-gates.md` has no row for a repository-name scan test, and this row adds no `tools/` checker, so there is no `tools/TOOL_DESCRIPTIONS.md` row either. The test carries `@pytest.mark.repo_scan` as the deleted fence test's whole-repository scan test did.
- Caller decision for the name set (this cycle): symbols and configuration keys only. File paths and table names are not scan names, because retired names survive as historical records inside the scan roots (`scripts/llmagent.egg-info/SOURCES.txt`, `tools/*_baseline.txt`, and the historical exception list in `tools/check_suppression_justification.py`) and in prose that describes the retained report shape; single-word retired function names are excluded because they collide with retained code. Measured at HEAD: 32 names (3 configuration keys, 20 memory symbols, 7 command symbols, 2 validators), 0 hits, and the historical groups that are excluded do carry hits, so the exclusion boundary is asserted by its own case.
- Caller decision for the historical-record boundary (this cycle): the cache-dir convention of the deleted fence test is kept, and `scripts/llmagent.egg-info/` plus `tools/*_baseline.txt` are excluded as historical records. `tests/` is not a scan root, so this test's own name list is not scanned; `docs/` is excluded per Out of scope.
- Recorded red state (amem009 documentation scope, not this row): `tests/tools` is 3 failed, 3209 passed. `tests/tools/test_check_compat_shims.py` (2) and `tests/tools/test_no_compatibility_policy_gate.py` (1) read the live documentation manifest, which still references removed symbols (`rebuild_vec()`, `prune_old_memories()`, `_link_duplicates()`, `on_session_start()`, `upsert()`, `count_vec()`), and `tests/tools/test_generate_reference_table.py` (2) reads the stale generated blocks.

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
- Method detail added at implementation: the historical records named by this document (this plan, the archived amem001 map) already live outside the scan roots, so the exclusion needs no code for them; the records inside the roots do, so the scan excludes the build artifact directory and the baseline files by name. Four cases: absence over the roots, the reintroduction fixture, the exclusion boundary, and the name-shape pin that keeps the set symbol and key names.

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
| 1 | Create the test named in Implementation > Target file | Completed | 20261205-173822 | 20261205-173822 |  written with the caller decisions - name set is symbols and configuration keys only (32 names), scan roots are the deleted fence test roots, historical records inside the roots (egg-info build artifact, tools/*_baseline.txt) are excluded besides the cache dirs. UNK-06 resolved: no tool-gate row and no TOOL_DESCRIPTIONS row, the test carries repo_scan as the fence test scan test did |
| 2 | Run the new scan and confirm it fails on a reintroduced retired name | Completed | 20261205-173822 | 20261205-173822 |  4 passed. The reintroduction fixture writes a retired name under a scan root in tmp_path and the scan reports it; the exclusion boundary case asserts a retired name in a historical record is not scanned, and the name-shape case keeps the set symbol and key names |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-173822 | 20261205-173822 | tests/tools/test_removed_memory_surface_scan.py 4 passed; tests/tools 3 failed 3209 passed - the 3 failures read the live documentation manifest (removed symbols in docs), the recorded amem009 red state. Gates clean except the recorded generate_reference_table --check drift. Accepted detect_stale_references finding for this Create row: new_target_exists for its own target, which now exists after the row lands unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-173822 | 20261205-173822 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
