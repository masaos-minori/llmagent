# Decide tools/ coverage measurement and pin the zero-test-reference tools

## Priority
Medium

## Summary
Record whether `tools/` belongs in coverage measurement, then add companion tests for the 23 `tools/` modules that no test file references today.

## Background
`pyproject.toml` `[tool.coverage.run]` sets `source = ["scripts"]`, so the measured `coverage.xml` covers 466 files, all under `scripts/` (parsed 2026-12-25); `diff-cover` therefore never sees a `tools/` file. The 2026-12-25 analysis mapped every test file's imports, `patch()` strings, and referenced tool filenames: 23 `tools/` modules have zero test references (Explicit in code, confidence High): `_adr_decision_identifier_rules`, `_detect_unexecuted_archive`, `_docs_content_policy_helpers`, `_docs_size_exceptions`, `_known_deviation_identifiers`, `_stepmap_delete_measurement`, `_validation_gate_ids`, `_workitem_archived_check`, `_workitem_pass_timestamp`, `_workitem_plan_scaffold`, `_workitem_release_unit_check`, `_workitem_route`, `_workitem_slug_rules`, `_workitem_status_check`, `_workitem_trace`, `apply_procedure_corrections`, `fix_procedure_decision_notes`, `fix_procedure_status_cells`, `normalize_execution_status_sections`, `replace_procedure_batch_notes`, `scan_import_graph`, `set_cycle_rows`, `summarize_pytest_failures`. They are live pipeline machinery: a whole-repository text scan shows each is referenced by other tools, gates, or workflow documents (for example `fix_procedure_status_cells` by 9 files), so this is a test gap, not dead code. Several private helpers are exercised indirectly through their parent tool's test (for example `_adr_decision_identifier_rules` via `check_adr_structure.py`); the analysis flagged them because no test names them. `toolcov001` (`issues/done/20261225-072843_toolcov001_four-untested-tools-lack.md`) already added companion tests for the four public tools the unreferenced-tool inventory flagged, but did not change coverage measurement.

## Problem
A regression in a shared pipeline helper — a workitem table reader, a gate-id list, a status writer — is invisible to every coverage gate and surfaces only as a failure during a live issue-to-plan-to-implementation run.

## Reason for Change
The pipeline toolchain is in continuous use (five pipeline cycles on 2026-12-25 alone), and `toolcov001` has just established the tools companion-test shape; the zero-reference list is fresh and measured.

## Implementation Intent
Two owner decisions, then implementation. Measurement: either add `tools/` to the coverage source (evaluating pytest import-path setup and CI runtime cost) or record the `scripts`-only scope and its reason in `rules/toolchain.md`. Pinning: companion tests per `toolcov001` shape under `tests/tools/`, prioritizing the shared `_*` helpers consumed by gated checkers and the status/batch writers used by every pipeline cycle.

## Target Files or Areas
- `pyproject.toml` `[tool.coverage.run]` and `.github/workflows/ci.yml` (only if measurement is extended)
- `rules/toolchain.md` (coverage-scope statement)
- new companion tests under `tests/tools/` for the 23 modules listed in Background

## Required Changes
- Record the coverage-scope decision in `rules/toolchain.md`.
- Add a test file that references each zero-reference module, or document a per-module exemption where the parent tool's test already exercises it.
- If measurement is extended, make `coverage run` import `tools/` and keep the full-suite runtime acceptable.

## Constraints
- No production-path access in tests.
- CI coverage runtime must stay within the existing budget if `tools/` joins the source.
- Companion tests pin observable CLI/helper behavior; do not redesign tools while testing them.

## Acceptance Criteria
- `rules/toolchain.md` states the coverage scope decision and its reason.
- Every module in the Background list is referenced by a test file or carries a recorded exemption.
- `tests/tools` passes and the validation gates are green; if measurement was extended, `coverage.xml` contains `tools/` classes.

## Testing Expectations
New companion tests plus `tests/tools`; `uv run python tools/run_validation_gates.py`; a coverage run before and after when measurement changes.

## Documentation Impact
`rules/toolchain.md` coverage line (decision record). `tools/TOOL_DESCRIPTIONS.md` changes only if a tool itself is fixed, which is out of scope here.

## Out of Scope
Retiring tools (the analysis found no dead code); restructuring or merging `tools/` modules; fixing tool behavior found broken by the new tests (file follow-up issues instead).

## Dependencies
N/A: none blocking. Pattern precedent: `issues/done/20261225-072843_toolcov001_four-untested-tools-lack.md` and `plans/done/20261225-095249_toolcov001_four-untested-tools-lack.md`.

## Unresolved Questions
Whether `tools/` joins the coverage source or the scripts-only scope is recorded as intentional (owner decision; runtime cost is unmeasured — Needs confirmation). Whether private `_helpers` need their own test files or may be satisfied by parent-tool companion tests.

## AI Implementation Instruction
Make the measurement decision first and record it before writing tests. Follow the `toolcov001` companion-test shape. Implement per module and report, without fixing, any broken behavior a new test exposes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan; found during the 2026-12-25 test-suite analysis
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-194709
- **Related target files**: `pyproject.toml`, `.github/workflows/ci.yml`, `rules/toolchain.md`, `tools`, `tests/tools`
