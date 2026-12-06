## Goal

Record the `docs/` scan-root decision in the scan test's docstring and name the docs-side enforcement.

## Scope
**Release unit**: N/A: not part of a release unit

Plan step 9 (Phase 9) of Plan `plans/20261205-193311_amem009_docs-manifests-sync.md`. Change Responsibility
(frozen row 20): Modify — record the `docs/` scan-root decision in the module docstring.

## Assumptions

- `SCAN_ROOTS` stays `scripts`, `config`, `deploy`, `tools`; the row changes the docstring only, not the scan roots.
- Adding `docs/` to `SCAN_ROOTS` cannot pass: the same name set reports 40 lines in 8 files, because documentation is
  required to name retired identifiers as historical record (Plan A8, `Design`).
- The docs-side enforcement already exists as the `removedfiles` check in `tools/check_docs_consistency.py` with the
  `is_historical_line` exemption in `tools/_docs_consistency_lib.py`.

## Design decisions

- A scan asserts absence, while documentation asserts historical presence; the two cannot share a root, so the
  boundary is recorded in the docstring, which is the only place the decision is written down (Plan `Design`).
- `UNK-03` is not acted on: `_HISTORICAL_MARKERS` is not extended, because the existing markers already cover the
  reworded lines.

## Alternatives considered

- Extending `SCAN_ROOTS` with `docs/` and adding an exemption list: rejected, because it fails on 40 lines in 8 files
  and duplicates an enforcement that already exists.

## Implementation
### Target file
`tests/tools/test_removed_memory_surface_scan.py`

### Procedure

Rewrite the docstring paragraph at `:17-18` so it states why `docs/` is not a scan root and names
`tools/check_docs_consistency.py` as the docs-side enforcement.

### Method

State the decision as a boundary: the scan asserts absence inside its roots, and documentation names retired
identifiers as historical record under the checker's `is_historical_line` exemption. No behavior change, so no test
assertion is added.

### Details

Lines to correct: `tests/tools/test_removed_memory_surface_scan.py:17-18` ("Historical records outside the scan roots
(plans, issues, implementations, docs) are not scanned; `docs/` is amem009's row."). `SCAN_ROOTS` at `:31` and the
name sets at `:37-45` are unchanged.

Step 3a findings recorded before execution:
- `:17-18` is confirmed at HEAD and the change is the docstring paragraph only. `SCAN_ROOTS` at `:31`, `TEXT_SUFFIXES`
  at `:32` and the name sets at `:37-85` are unchanged, so the fence behavior is unchanged and the test passes 4 tests.
- The Plan's feasibility numbers (40 lines in 8 files) are a measurement at the Plan's HEAD, not the current state.
  Re-run over `docs/` with the same name set after rows 3-15, 19 and 21 are applied, the count is 4 lines in 4 files
  (`governance_03:189`, `agent_04_03:64`, `agent_08_03:70`, `agent_11_02:52`), and all 4 lines carry a marker that
  `is_historical_line` accepts. The decision stands on the same grounds, but the recorded count is historical.
- `TEXT_SUFFIXES` does not include `.md`, so a `docs/` scan root under the current configuration would scan no
  documentation and pass vacuously. The rejection of extending `SCAN_ROOTS` rests on two facts, namely markdown is
  outside the suffix set, and with markdown coverage the scan fails on lines that must name retired identifiers as
  historical record. This is recorded here rather than added to the docstring, because the procedure's Method defines
  the docstring content.
- `bandit` reports 8 B101 assert_used findings on this file, all Low severity in the test assertions, which is the
  existing condition of the file and outside the CI gate scope (`-ll` medium and above over `scripts/`). The docstring
  change adds no code, so no new finding.

## Compatibility considerations

No runtime consumer reads `docs/`; the only consumer of this docstring is a reader. The test is the fence for the
removed name set, so its roots and name sets must not change as a side effect of the wording.

## Security considerations

N/A: test docstring.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/tools/test_removed_memory_surface_scan.py -q`: passes with `SCAN_ROOTS` unchanged (AC-005).
- `uv run ruff format --check tests/tools/test_removed_memory_surface_scan.py`, `uv run ruff check`,
  `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`.
- `uv run python tools/run_validation_gates.py` after `git add -N` for the changed file.

## Completion criteria

`SCAN_ROOTS` still excludes `docs/`, the docstring names `tools/check_docs_consistency.py` as the docs-side
enforcement, and the test passes unchanged (AC-005, AC-007).

## Out of Scope

`tools/check_docs_consistency.py` and `tools/_docs_consistency_lib.py`, which are reference rows; `tests/docs/test_command_docs_sync.py`,
which this Plan does not change (`UNK-01`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the docstring paragraph at `:17-18` per Procedure/Method/Details | Completed | 20261206-083718 | 20261206-083718 | Plan step 9, frozen row 20 rewrote the docstring paragraph at :17-18 so it states why docs/ is not a scan root and names tools/check_docs_consistency.py as the docs-side enforcement. SCAN_ROOTS and the name sets are unchanged |
| 2 | Run the targeted test and the validation sequence (`rules/toolchain.md`) | Completed | 20261206-083718 | 20261206-083718 | `uv run pytest tests/tools/test_removed_memory_surface_scan.py -q` targeted test passes 4 tests. ruff format --check and ruff check are clean, mypy reports no issues in 686 source files, lint-imports keeps 10 contracts, bandit reports only the 8 existing B101 Low assert findings in the test assertions |
| 3 | Run `uv run python tools/run_validation_gates.py` | Completed | 20261206-083718 | 20261206-083718 | `rules/tool-gates.md` gates pass. Finding - the procedure document had to write the bandit rule name without backticks for tools/detect_stale_references.py |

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
- **Requirement ID**: `REQ-004` (the `docs/` scan-root decision is recorded and the docs-side enforcement is named); `AC-005`, `AC-007`
- **Source issue**: `issues/20261127-085937_amem009_docs-manifests-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261205-193311_amem009_docs-manifests-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261205-193311
- **Related target files**: `tests/tools/test_removed_memory_surface_scan.py`
