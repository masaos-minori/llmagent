## Goal
- Make `tools/detect_stale_references.py` read backtick-quoted paths from a single line only, and turn an unresolvable name into an ordinary `source_missing` finding with a shortened detail instead of a filesystem probe or traceback.

## Priority
Medium

## Scope
- **In-Scope**: the three multi-line-reachable backtick patterns of `tools/detect_stale_references.py` (`:151`, `:155`, `:234`); the name-length and filesystem-error guards around the existence checks; companion tests in `tests/tools/test_detect_stale_references.py`; the copy-pattern scan record (report-only)
- **Out-of-Scope**: changing which constructs the detector checks (the Issue's Out of Scope); fixing the other tools' backtick patterns found by the scan (reported here; `tools/check_procedure_target_existence.py`, one of the copies, is already approved for retirement by the `procaid001` decision)
- **Dependencies**: N/A: none

## Background
- The tool is Step 2 of `skills/code-implementation/workflow.md` (any mismatch aborts the cycle) and a fast-mode gate for changed work items (`rules/tool-gates.md`), so a false finding blocks unrelated work.
- The Issue was found 2026-12-20 while filing `issues/done/20261220-121041_testwait001_slow-test-real-waits.md`: a backticked word followed by a slash paired the closing backtick with a later opening backtick; the span was reported as a missing source file, and one draft shape reportedly ended in an `OSError: [Errno 36] File name too long` traceback.
- Re-verification at HEAD `6177a79e2` (Python 3.14.10): the misfire reproduces — a scratch document gave `source_missing: Source file does not exist: / text) hold. Keep the ` — but the crash does not reproduce: `Path.exists()` on a 300-character name returns `False` (pathlib catches `OSError`), `rglob` with a 300-character pattern succeeds, and the tool reported the long span as an ordinary finding, exit `1`, no traceback. The traceback remains unexplained; the fix removes both the misfire and the filesystem probing of garbage names.
- Why only one finding appears for a document with two garbage spans: `_TARGET_FILE_RE` is the fallback that extracts the single `target_file` when a procedure has no `### Target file` section (`tools/detect_stale_references.py:583-591`), and the first match ends the check at `:604-607`.

## Problem
- `` `(/[^`]+)` `` (`tools/detect_stale_references.py:151`) lets the captured span cross line breaks because `[^`]` matches them, so the opening backtick of a match can be the closing backtick of an earlier span; a correct document is then reported stale, or a garbage span reaches the filesystem checks.
- The same multi-line reach exists in `_TARGET_FILE_SECTION_RE` (`:155`, `([^`]+)`) and in the symbol part of `_SCOPED_PATH_RE` (`:234`, `(?:::[^`]*)?`); `_SYMBOL_RE` (`:77`, `[^`\s]+`) is already line-safe.
- Existence checks run on whatever the pattern captured: `source_path.exists()` at `:604` and `:703`, and `candidate.exists()` plus `source_dir.rglob(basename)` at `:311-315`, with no name sanity check and no error handling around the block.

## Reason for Change
A gate that misfires on correctly written documents and can be pushed into filesystem calls with multi-hundred-byte garbage names blocks `code-implementation` Step 2 and the fast gate for reasons unrelated to the change under review.

## Implementation Intent
Tighten the three patterns to single-line classes, guard the existence-check paths (name longer than 255 bytes is reported as a finding with a shortened detail without touching the filesystem; `OSError`/`ValueError` from the `_load_scoped_source` block is treated as not-found), and pin every shape with new companion tests while keeping the file at or under its recorded module-size ceiling.

## Requirements
- `REQ-001`: No backtick pattern that feeds a path or symbol lookup may capture across a line break: `_TARGET_FILE_RE` and `_TARGET_FILE_SECTION_RE` use `[^`\n]`, and the symbol part of `_SCOPED_PATH_RE` uses `[^`\n]*`.
- `REQ-002`: An unusable name never reaches an unguarded filesystem call: a captured name longer than 255 bytes is reported as `source_missing` with a shortened detail (no `exists()` or `rglob()` probe), and the `_load_scoped_source` exists/rglob/read block is wrapped in `except (OSError, ValueError)` treated as not-found.
- `REQ-003`: Behavior that works today is unchanged: a genuine single-line absolute path citation that does not exist is still reported, and the tool's exit codes are unchanged (`1` stale, `0` clean).
- `REQ-004`: `tools/detect_stale_references.py` stays at or under its recorded ceiling of `43072` B (`tools/check_module_size_tools_baseline.txt:6`); the guard additions are paid for by tightening the docstring of the same function they modify, so the tools size gate needs no baseline edit.
- `REQ-005`: The other-tool copy scan is recorded (report-only): the same multi-line reach exists in `tools/check_adr_preservation.py:94`, `tools/check_procedure_target_existence.py:32` (fed into an existence check; that file is approved for retirement by the procaid001 decision), `tools/_adr_matrix_core.py:50`, `tools/verify_plan_symbol_counts.py:32`, `tools/check_docs_consistency.py:672`, and `tools/check_docs_quality.py:159`; none is changed by this Plan.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/detect_stale_references.py` | Modify patterns `:151`, `:155`, `:234`; add the length guard at the target-file extraction and companion path check; wrap the `_load_scoped_source` filesystem block; tighten that function's docstring to pay for the size | The multi-line capture and the unguarded existence checks both live here | REQ-001, REQ-002, REQ-003, REQ-004; AC-001..AC-004 | Patterns at `:151`/`:155`/`:234` (`:77` already line-safe); existence calls at `:604`, `:703`, `:311-315`; size `43072` B equals the ceiling at `tools/check_module_size_tools_baseline.txt:6` (all checked in Step 3, misfire reproduced at HEAD `6177a79e2`) | `tests/tools/test_detect_stale_references.py` | Verified |
| `tests/tools/test_detect_stale_references.py` | Modify: add the cross-line, long-name, scoped-symbol, and real-missing-path regression tests | The companion must pin both fixed shapes and the preserved behavior | REQ-003, REQ-004; AC-001..AC-004 | Companion file exists with 140 test definitions (`grep -c` in Step 3); no test covers the two Issue shapes | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_module_size.py` | Baseline semantics (ceiling; `--update-baseline` exists but `rules/tool-gates.md:22` records the tools baseline as shrink-only, so the Plan keeps the file under `43072` B instead of raising the row) | REQ-004 |
| `tools/detect_stale_references.py:575-612` | The fallback target extraction and the `source_missing` report point the length guard modifies | REQ-002 |
| `tools/detect_stale_references.py:296-322` | `_load_scoped_source`, the filesystem block to wrap and the docstring to tighten | REQ-002, REQ-004 |

## Acceptance Criteria
- `AC-001` (REQ-001): the Issue's misfire shape (closing backtick followed by a slash, opening backtick on a later line) produces no `source_missing` finding and exit `0` on an otherwise clean document.
- `AC-002` (REQ-002): a 300-byte single-line absolute path produces one `source_missing` finding naming a shortened version of the text, with no exception and no filesystem probe.
- `AC-003` (REQ-003): a genuine missing single-line path (e.g. `scripts/agent/not_a_file.py`) is still reported with exit `1`; all pre-existing companion tests pass unchanged.
- `AC-004` (REQ-004): `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` exits `0` with `detect_stale_references.py` at or under `43072` B, and `ruff`, `mypy`, and the fast gate pass.
- `AC-005` (REQ-005): this Plan records the six copy-scan sites and their disposition (fixed here, retired via `procaid001`, or report-only), verifiable from REQ-005 and the Design section.

## Tests
- New unit tests in `tests/tools/test_detect_stale_references.py`: (1) cross-line pairing gives no path finding; (2) a 300-byte single-line absolute path gives a shortened `source_missing` detail and no exception; (3) a scoped citation whose symbol part would span a line break is not captured (`:234` regression); (4) a genuine missing single-line path still produces `source_missing` (behavior preserved); (5) `_load_scoped_source` returns not-found for a name that raises `ValueError` (NUL-containing) or `OSError` instead of propagating.
- Targeted run: `uv run pytest tests/tools/test_detect_stale_references.py -m "not integration and not production_paths_allowed"`.
- Scratch reproduction before the change (the Issue's AI Implementation Instruction): the two shapes were already reproduced under `/tmp/opencode` at HEAD `6177a79e2` (Background); the same scratch documents are re-run after the change.
- `uv run python tools/run_validation_gates.py` (fast) after the change; the scratch documents are never placed inside the repository tree.

## Documentation Impact
N/A: the Issue records no documentation requirement; the optional docstring line about the single-line rule is part of the tool change itself, not a `docs/*.md` update.

## Assumptions
- The 255-byte threshold names Linux `NAME_MAX` (`pathconf` on this host); a name longer than it cannot be a real citation on this platform.
- Keeping the file under the ceiling by tightening the docstring of the function being modified is a related change, not unrelated cleanup (`AGENTS.md` rule 5).
- Historical run records and archived documents that quote the old crash stay as written (no edit).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The source of the 2026-12-20 `OSError: [Errno 36]` traceback, not reproducible at HEAD `6177a79e2` on Python 3.14.10 (`Path.exists()` returned `False` for a 300-char name; the tool reported the long span as a finding) | The exact scratch document and command that produced the traceback | Not material: the fix removes the misfire by construction and forbids filesystem probing of over-long names, so the crash shape cannot recur; recorded in Background | False |
| UNK-02 | Whether other tools copy the same pattern (the Issue's Unresolved Question) | None remaining: scan recorded in Design and REQ-005 | Resolved by the Step 3 copy scan (six sites, report-only; one already retired via `procaid001`) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/detect_stale_references.py` | Modify | Medium: `code-implementation` Step 2 and the fast gate run this tool on every work item | 5 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_detect_stale_references.py` | Modify | Low: test additions | 3 | High (100% single author) | not applicable (rsynced) |

## Design
Path A classification: two target rows, direct verification in Step 3 with reproduced shapes; the change stays inside the tool and its companion test.

- Copy scan (the Issue's Unknown, resolved): `grep` over `tools/` and `scripts/` for backtick classes `[^`]` and `[^`]*` found the six sites listed in REQ-005. Only `tools/detect_stale_references.py` (fixed here) and `tools/check_procedure_target_existence.py` (approved retirement under the `procaid001` decision) feed captured spans into filesystem existence checks; the other four are report-only parsers or count checks. No fix lands in them.
- Pattern changes: `:151` `` `(/[^`]+)` `` → `` `(/[^`\n]+)` ``; `:155` `([^`]+)` → `([^`\n]+)` (review verdict per the Issue's Required Changes: same reach class, harmless in normal documents, tightened for consistency); `:234` `(?:::[^`]*)?` → `(?:::[^`\n]*)?`. `_SYMBOL_RE` `:77` already excludes whitespace and stays.
- Length guard: at the target-file extraction (`:583-591`) and the companion check (`:703`), a captured name whose final component exceeds 255 bytes is reported as `source_missing` with a shortened detail (first 40 characters plus an ellipsis marker) and no `exists()`/`rglob()` call. This makes the errno-36 shape structurally impossible and satisfies the Issue's "report a finding that names the offending text (shortened)".
- `_load_scoped_source` guard: the `exists()` / `rglob()` / `read_text()` block is wrapped in `except (OSError, ValueError)` treated as not-found (`cache[path] = None`), because the Issue's Required Change 2 names both exception types; evidence recorded that pathlib already absorbs most of these on this runtime, so the guard is defense in depth, not the fix for the reproduced misfire.
- Size budget: pattern edits add 3 bytes; the guards add roughly 150 B; the same function's multi-line docstring (`tools/detect_stale_references.py:298-307`) and the extraction comment are tightened to keep the file at or under `43072` B. Precedent shows baseline rows for this file have been corrected before (commit ce010ca13), but `rules/tool-gates.md:22` records the tools baseline as shrink-only, so the Plan pays with in-function tightening instead of raising the row.
- Predictable fallout check (Step 3): module size is the binding constraint above; skill size `not affected: no covered instruction file gains text`; pinned counts `not affected: the companion tests build fixture text, no repo-wide count pin involves this tool`; tool inventory `not affected: no tool added or removed`; generated blocks `not affected`.
- Validation quality baseline: `N/A: no scripts/ Python target` (`rules/toolchain.md` section 7 measures coverage only for `scripts/`).
- Behavior-preservation risk from the single-line fix: a procedure that previously (accidentally) resolved its `target_file` through a cross-line span now falls back to "no target file found" (`cls.clean()` at `:589-591`); no live procedure document was found with such a span (the gate runs clean at HEAD), so the accepted trade-off is losing accidental matches only.

## Implementation steps
1. **Phase 1: Single-line patterns**
   - [ ] Change `:151`, `:155`, and `:234` to the single-line classes recorded in Design (REQ-001; File Path `tools/detect_stale_references.py`)
   - [ ] Run the scratch misfire document from `/tmp/opencode` and confirm the garbage span is no longer captured (REQ-001, AC-001)
2. **Phase 2: Guards with size budget**
   - [ ] Add the 255-byte length guard with shortened `source_missing` detail at the target extraction and the companion check (REQ-002; File Path `tools/detect_stale_references.py`)
   - [ ] Wrap the `_load_scoped_source` filesystem block in `except (OSError, ValueError)` treated as not-found (REQ-002; File Path `tools/detect_stale_references.py`)
   - [ ] Tighten the docstrings and comments of the touched function so the file stays at or under `43072` B; confirm with `wc -c` and the tools size gate (REQ-004, AC-004; File Path `tools/detect_stale_references.py`)
3. **Phase 3: Tests and verification**
   - [ ] Add the five companion tests recorded in Tests (REQ-003, REQ-004; File Path `tests/tools/test_detect_stale_references.py`)
   - [ ] Run `uv run pytest tests/tools/test_detect_stale_references.py -m "not integration and not production_paths_allowed"`, `ruff format`, `ruff check`, `mypy` on the tool, `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`, and `uv run python tools/run_validation_gates.py` (REQ-003, REQ-004, AC-003, AC-004)
   - N/A deploy step: no `scripts/` or `config/` change, so `skills/deploy/SKILL.md` hand-off does not apply.
   - [ ] Confirm the REQ-005 copy-scan record in this Plan lists all six sites with their disposition before the cycle report (REQ-005, AC-005; N/A: no target file, verification against the Plan document itself)

### Release units
N/A: no release unit (each phase validates alone: the pattern changes are testable against the scratch documents before the guards exist, and the guards are testable against the companion tests alone)

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/detect_stale_references.py` | Unit (companion file) | `uv run pytest tests/tools/test_detect_stale_references.py -m "not integration and not production_paths_allowed"` | All 140 existing tests plus the 5 new ones pass |
| `tools/detect_stale_references.py` | Scratch reproduction (outside the repository tree, under `/tmp/opencode`) | `uv run python tools/detect_stale_references.py /tmp/opencode/stalebt_repro.md --source-dir scripts --no-siblings` and the long-span document | Misfire document exits `0` with no finding; long-span document exits `1` with a shortened `source_missing` detail and no traceback |
| `tools/detect_stale_references.py` | Size gate | `wc -c tools/detect_stale_references.py`; `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | Size at or under `43072` B; exit `0` with no new violation and no baseline row edit |
| Whole repository | Fast gate | `uv run python tools/run_validation_gates.py` | Same selections and `Pass` as the pre-change run (AC-004) |
| Static analysis | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy tools/detect_stale_references.py` | Clean |

## Risks
- **Risk**: the single-line fix loses a legitimate multi-line fallback match a live document relied on → **Mitigation**: the fallback only supplies `target_file` when a document lacks a `### Target file` section, which is already a degenerate shape; the fast gate on the current tree runs clean, and the new tests pin the preserved single-line behavior (AC-003).
- **Risk**: the size budget forces aggressive comment cuts that hide rationale → **Mitigation**: only the docstring of the modified function and the extraction comment are tightened; the reproduction evidence lives in this Plan, which is the durable record.
- **Risk**: the shortened detail hides the full offending text from the operator → **Mitigation**: the detail names the first 40 characters plus an ellipsis marker, and the document itself still contains the full text for the author to fix.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Single-line patterns (tool patterns + scratch check) | Completed | — | 20261221-153341 |  |
| 2 | Guards with size budget (tool guards + size confirmation) | Completed | — | 20261221-153341 |  |
| 3 | Tests and verification (companion tests + gate runs) | Completed | — | 20261221-153341 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-113921_01_tools_detect_stale_references.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261221-113921_02_tests_tools_test_detect_stale_references.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-122354_stalebt001_stale-backtick-span.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-074945
- **Evidence revision**: d4342e9ef66f3438c5341c3709ede1b2fae4ee49
- **Related target files**: `tools/detect_stale_references.py`, `tests/tools/test_detect_stale_references.py` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (single-line pattern) and Problem facts (:151/:155/:234) | `tools/detect_stale_references.py` | 1, 2 | AC-001, AC-002, AC-003, AC-004 | `tests/tools/test_detect_stale_references.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (catch OS errors, shortened finding) | `tools/detect_stale_references.py` | 1, 2 | AC-001, AC-002, AC-003, AC-004 | `tests/tools/test_detect_stale_references.py` | Explicit in issue |
| REQ-003 | Issue Constraints (keep reporting real missing paths; keep exit codes) | `tools/detect_stale_references.py` | 1, 2 | AC-001, AC-002, AC-003, AC-004 | `tests/tools/test_detect_stale_references.py` | Explicit in issue |
| REQ-004 | Issue Constraints (module size ceiling) and Acceptance Criteria (tests, ruff, mypy) | `tools/detect_stale_references.py` | 1, 2 | AC-001, AC-002, AC-003, AC-004 | `tests/tools/test_detect_stale_references.py` | Explicit in issue |
| REQ-003 | Issue Constraints (keep reporting real missing paths; keep exit codes) | `tests/tools/test_detect_stale_references.py` | 3 | AC-001, AC-002, AC-003, AC-004 | `tests/tools/test_detect_stale_references.py` | Explicit in issue |
| REQ-004 | Issue Constraints (module size ceiling) and Acceptance Criteria (tests, ruff, mypy) | `tests/tools/test_detect_stale_references.py` | 3 | AC-001, AC-002, AC-003, AC-004 | `tests/tools/test_detect_stale_references.py` | Explicit in issue |
| REQ-005 | Issue Out of Scope (report copies found elsewhere) and Unresolved Questions | N/A: verification only, no file row | 3 | AC-005 | Phase 3 record check of the copy-scan list | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-113921 -->
