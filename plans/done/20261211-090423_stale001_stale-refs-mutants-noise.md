## Goal
- Make `tools/detect_stale_references.py` give the same verdict for the same tracked content on a machine that holds the gitignored `mutants/` mutation-testing tree and on a fresh checkout, by excluding `mutants/` from its repository-wide basename and symbol scans, pinned by fixtures, without growing the tool past its recorded size.

## Priority
Medium

## Scope
- **In-Scope**: add `mutants` to the excluded directory names that the basename fallback of `_load_scoped_source` and the symbol search of the tool already share; add a fixture with a stale copy only under `mutants/` (reported as not found) and a counter-fixture with a real file outside `mutants/` (still resolves); keep the tool at or below 40884 bytes by offsetting the added bytes inside the touched definition or its comment.
- **Out-of-Scope**: how the detector scopes citations, parses line ranges, or resolves sibling-procedure declarations; a general "skip every gitignored directory" rule; moving, cleaning, or modifying the local `mutants/` directory or the mutation-testing setup; editing `tools/check_module_size_tools_baseline.txt`; the wording of the procedure that exposed the problem (already corrected); exit codes and report format of the tool.
- **Dependencies**: N/A: none. No other open Issue or Plan targets this tool (checked in Step 3 by searching `plans/` and `issues/` for the tool name).

## Background
- A post-sync validation gate failed on a procedure document with `line_out_of_bounds: Lines 87-95 exceed pin_ops.py length (42)`. No `pin_ops.py` exists under `scripts/`; the only match was `mutants/scripts/agent/memory/pin_ops.py` (42 lines), which the detector treated as the cited file.
- `_load_scoped_source` resolves a cited name directly and otherwise accepts a single `rglob(basename)` hit that is not under a directory named in `_NOISE_DIR_NAMES` (`.venv`, `.tox`, `.git`, `__pycache__`, `node_modules`). `mutants/` is not in that set.
- `mutants/` is a gitignored local mutation-testing copy (22 MB on the reporting machine) that is absent from a fresh checkout and from CI, so the result is not reproducible outside the machine that ran mutation testing.
- `tools/check_module_size_tools_baseline.txt` records `detect_stale_references.py` at exactly 40884 bytes, the current size; the baseline only shrinks, so net growth fails the tools size gate.

## Problem
The same procedure document can pass or fail the stale-reference gate depending on whether the developer once ran mutation testing, and the failure message points at a file that is not part of the repository.

## Reason for Change
A validation gate must give the same result for the same tracked content. The divergence already blocked a push and was resolved only by rewording a correct document. No repository file is wrong; the gate is unreliable on machines that hold a `mutants/` tree.

## Implementation Intent
Treat the mutation-testing tree like the other build and vendored trees: add one name to the single shared set of excluded directory names. Direct-path resolution, the single-candidate rule, the exit codes, and the report format stay as they are. Write the fixtures first so they fail before the change, then change the set, and offset the 11 added bytes inside the touched definition or its comment.

## Requirements
- `REQ-001`: `mutants` MUST be an excluded directory name for every repository-wide scan that uses `_NOISE_DIR_NAMES` (the basename fallback and the symbol search); a stale copy of a cited file only under `mutants/` MUST yield the same result as when `mutants/` is absent (not found).
- `REQ-002`: A real file outside `mutants/` MUST still resolve by basename when it is the single candidate, and direct-path resolution, the single-candidate rule, exit codes, and report format MUST NOT change.
- `REQ-003`: `tools/detect_stale_references.py` MUST NOT exceed 40884 bytes after the change (measured before and after), and `tools/check_module_size_tools_baseline.txt` MUST NOT be edited.
- `REQ-004`: Fixtures MUST pin REQ-001 and REQ-002 with `tmp_path` trees; the stale-copy fixture MUST fail before the change and pass after it.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/tools/test_detect_stale_references.py` | Add the stale-copy-under-`mutants/` fixture, the real-file-outside-`mutants/` counter-fixture, and a symbol-search case, following the existing noise-directory tests | Reproduce the behavior before the fix and pin the exclusion afterwards; no case covers `mutants/` today | REQ-001, REQ-002, REQ-004; Acceptance Criteria 1, 2, 3 | `test_noise_directory_matches_excluded` (line 641) and `test_presence_search_skips_noise_directories` (line 728) cover only `.venv`; no `mutants` match in the file (checked in Step 2) | `tests/tools/test_detect_stale_references.py` | Verified |
| `tools/detect_stale_references.py` | Add `mutants` to `_NOISE_DIR_NAMES` and keep the file at or below 40884 bytes | The set at line 199 omits `mutants`; both `_load_scoped_source` (lines 274-275) and the symbol search (lines 374-376) read it | REQ-001, REQ-002, REQ-003; Acceptance Criteria 1, 2, 4 | `wc -c` reports 40884 bytes, equal to the baseline row in `tools/check_module_size_tools_baseline.txt` line 6; no tracked file lives under a `mutants/` directory (`git ls-files` found none) (checked in Step 2) | `tests/tools/test_detect_stale_references.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks.
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_module_size_tools_baseline.txt` | Records the 40884-byte ceiling of the tool; read to measure against it, never edited | REQ-003 |
| `tools/TOOL_DESCRIPTIONS.md` | Its row for this tool does not name the excluded directories (checked in Step 3 with `rg` for `noise`, `vendored`, `node_modules`, `.venv`), so it stays unchanged | REQ-001 |
| `.gitignore` | Line 234 lists `mutants/` as a gitignored local tree | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-004): with a stale copy of a cited file only under `mutants/`, `_load_scoped_source` returns `None`, the same result as when `mutants/` is absent.
- AC-2 (REQ-002, REQ-004): a real file outside `mutants/` still resolves by basename when it is the single candidate, even when a copy also exists under `mutants/`.
- AC-3 (REQ-004): the new stale-copy fixtures fail before the tool change and pass after it; `uv run pytest tests/tools/test_detect_stale_references.py -q` passes.
- AC-4 (REQ-003): `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` reports no regression and `wc -c tools/detect_stale_references.py` is at most 40884.
- AC-5 (REQ-001): `uv run python tools/run_validation_gates.py --base 911065c79` (or the equivalent gate over `implementations/*.md` changed files) passes on a machine that has a `mutants/` tree, when that revision exists in the repository.

## Tests
- `REQ-001`, `REQ-004`: a `tmp_path` tree with `mutants/x/ghost.py` and no real file; `_load_scoped_source(tmp_path, "ghost.py", {})` is `None`.
- `REQ-002`, `REQ-004`: a tree with the real file under `scripts/` and a copy under `mutants/`; the call returns the real content.
- `REQ-001`, `REQ-004`: a symbol present only in a file under `mutants/` is reported absent by the symbol search, mirroring `test_presence_search_skips_noise_directories`.
- Mutation check: remove `mutants` from the set and confirm the new fixtures fail.

## Documentation Impact
N/A: no `docs/*.md` change. `tools/TOOL_DESCRIPTIONS.md` does not name the excluded directories (checked in Step 3), so no row changes (REQ-001).

## Assumptions
- Adding a name to the existing set is the intended small change; a general "skip every gitignored directory" rule is not wanted (the Issue assumes this; recorded as UNK-01, non-blocking).
- No tracked repository path contains a directory component named `mutants`, so the exclusion cannot hide a real source file (`git ls-files` found none).
- Offsetting 11 bytes is possible inside the touched definition or its comment without changing behavior.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a more general rule (skip every gitignored directory) is wanted instead of a listed name | No maintainer statement; the Issue chose the smaller change | Keep the listed name; file a separate Issue if the maintainer wants the general rule | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/tools/test_detect_stale_references.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tools/detect_stale_references.py` | Modify | Medium: runs as a fast-mode gate once per changed `implementations/*.md` procedure; only the basename fallback and symbol scan change on machines with `mutants/` | N/A | N/A | not applicable (rsynced) |

## Design
- Path A (2 target files, no public or runtime-facing interface, no schema), decided in Step 3 and unchanged in Step 5.
- Only one definition changes: `_NOISE_DIR_NAMES` at `tools/detect_stale_references.py:199`. Its two readers (`_load_scoped_source` lines 274-275 and the symbol search lines 374-376) already use it, so the Issue's check of "other scans" resolves as: the file-name scan `_docs_file_names` at line 292 searches only under `docs/` and needs no change. No other `rglob` exists in the file (checked in Step 3).
- Size: `, "mutants"` adds 11 bytes. Shorten the comment above the set (lines 196-198) by at least 11 bytes while keeping its meaning, and confirm with `wc -c` before and after.
- Consumer scan: no symbol is renamed or removed; `_NOISE_DIR_NAMES` is referenced only inside this file (`rg` over `tools`, `tests`, `scripts` found no other user) — not affected.
- Predictable fallout: module size gate is the 40884-byte baseline (REQ-003); no tool is added or removed, so `tools/TOOL_DESCRIPTIONS.md` is not affected; no covered instruction file gains text; no pinned count or generated block applies.
- Validation quality baseline (Step 5): `radon cc` shows every function at grade A or B for the file (no change planned); `vulture --min-confidence 80` exit 0; `bandit -c pyproject.toml` reports no finding. diff-cover: `N/A: coverage measures scripts/ only and no scripts/ file changes`.

## Implementation steps
1. **Phase 1: Reproduce with fixtures**
   - [ ] Add the stale-copy-under-`mutants/` fixture, the real-file counter-fixture, and the symbol-search case; run them and confirm the stale-copy cases fail (REQ-001, REQ-002, REQ-004; `tests/tools/test_detect_stale_references.py`)
2. **Phase 2: Fix the excluded-name set**
   - [ ] Measure `wc -c`, add `mutants` to the set, shorten the adjacent comment so the file stays at most 40884 bytes, and re-run the tests (REQ-001, REQ-002, REQ-003; `tools/detect_stale_references.py`)
3. **Phase 3: Verification (no deploy step)**
   - [ ] Run ruff format and check, `uv run mypy tools/detect_stale_references.py`, `uv run bandit tools/detect_stale_references.py`, the tools size gate, the mutation check, a smoke run on live `implementations/` files, and `uv run python tools/run_validation_gates.py` (REQ-001, REQ-003, REQ-004; `tools/detect_stale_references.py`, `tests/tools/test_detect_stale_references.py`). No file under `scripts/` or `config/` changes, so no deploy step is required.

### Release units
**Unit**: noise-set-fix | **Phases**: 1, 2 | **Reason**: the Phase 1 fixtures fail until the Phase 2 change lands, so the two phases cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_detect_stale_references.py` | Unit with `tmp_path` fixtures | `uv run pytest tests/tools/test_detect_stale_references.py -q` | New fixtures fail before Phase 2 and pass after it |
| `tools/detect_stale_references.py` | Size gate, lint, type, security | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`; `uv run ruff check tools/detect_stale_references.py`; `uv run mypy tools/detect_stale_references.py`; `uv run bandit tools/detect_stale_references.py` | No regression; no findings |
| `tools/detect_stale_references.py` | Smoke run on live data | `uv run python tools/detect_stale_references.py <live implementations/*.md>` and `uv run python tools/run_validation_gates.py` | Same verdict with and without `mutants/` |

## Risks
- **Risk**: the added 11 bytes push the tool past its baseline and fail the size gate → **Mitigation**: measure before and after, and shorten the adjacent comment inside the same definition (REQ-003).
- **Risk**: a future tracked directory named `mutants/` would be skipped by the fallback → **Mitigation**: none exist today (`git ls-files`); the same trade-off already applies to the other listed names, and the fixture documents the behavior.
- **Risk**: the stale-copy fixture passes before the change on a machine whose `rglob` order hides the problem → **Mitigation**: the fixture holds exactly one candidate under `mutants/`, so the pre-change result is deterministic.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reproduce with fixtures in `tests/tools/test_detect_stale_references.py` | Completed | — | 20261211-095416 |  |
| 2 | Add `mutants` to the excluded set in `tools/detect_stale_references.py`, size-neutral | Completed | — | 20261211-095416 |  |
| 3 | Verification: lint, type, bandit, size gate, mutation check, smoke run, validation gates | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-092752_01_tests_tools_test_detect_stale_references.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261211-092752_02_tools_detect_stale_references.py.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261210-094844_stale001_stale-refs-mutants-noise.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-090423
- **Evidence revision**: 4d837de2b32e8150849ad213a3a4e7ff62fe1689
- **Related target files**: `tests/tools/test_detect_stale_references.py`, `tools/detect_stale_references.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes 1; Background (cause at lines 199, 268-281) | `tests/tools/test_detect_stale_references.py` | 1, 3 | AC-1, AC-5 | `tests/tools/test_detect_stale_references.py` | Confirmed by repository evidence |
| REQ-002 | Issue Constraints 1; Required Changes 2 | `tests/tools/test_detect_stale_references.py` | 1, 3 | AC-2 | `tests/tools/test_detect_stale_references.py` | Explicit in issue |
| REQ-004 | Issue Required Changes 2; Testing Expectations | `tests/tools/test_detect_stale_references.py` | 1, 3 | AC-1, AC-2, AC-3 | `tests/tools/test_detect_stale_references.py` | Explicit in issue |
| REQ-001 | Issue Required Changes 1; Background (cause at lines 199, 268-281) | `tools/detect_stale_references.py` | 2, 3 | AC-1, AC-5 | `tests/tools/test_detect_stale_references.py` | Confirmed by repository evidence |
| REQ-002 | Issue Constraints 1; Required Changes 2 | `tools/detect_stale_references.py` | 2, 3 | AC-2 | `tests/tools/test_detect_stale_references.py` | Explicit in issue |
| REQ-003 | Issue Required Changes 3; Constraints 3 | `tools/detect_stale_references.py` | 2, 3 | AC-4 | `tests/tools/test_detect_stale_references.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-092752 -->
