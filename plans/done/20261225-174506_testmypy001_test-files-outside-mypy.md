## Goal
- Extend the mypy gate (CI, pre-commit through `pyproject.toml`, tox, the validation-gate definition and the documents that quote it) from `scripts/ tests/eventbus tools` to also cover `tests/deploy`, `tests/docs` and three test files after fixing their 23 type errors without any `type: ignore`; record the rest of `tests/` as a measured backlog.

## Priority
Low

## Scope
- **In-Scope**: fix the 23 errors in three test files; add those files and the two already-clean directories to the gate in all six places that name the invocation; refresh the rule text; record the per-directory backlog.
- **Out-of-Scope**: the other test directories (about 2,350 errors, measured below); any `type: ignore`; the pyright alternate run; changing mypy options in `pyproject.toml` other than `files`; one-run checking of all `tests/` (blocked by duplicate `conftest` modules).
- **Dependencies**: N/A: none

## Background
The CI invocation is `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and is repeated in six places (`.github/workflows/ci.yml:27`, `tox.ini:30`, `pyproject.toml:131`, `tools/_validation_gate_toolchain.py:56-64`, `rules/toolchain.md:26`, `skills/python-lint-typecheck/workflow.md:55,173`); `rules/coding.md:94` states the scope. Test files outside that scope accumulate errors unseen. No owner decision on the scope is recorded anywhere yet (`rg -i 'extend|in steps' rules/toolchain.md` finds nothing, checked at procedure time, correcting an earlier draft that said otherwise); the recommended and adopted decision is to extend the gate in steps, and this Plan is step 1 and records the decision (REQ-004).

## Problem
Measured in Step 2 on HEAD `eadadb91c`, one `uv run mypy --no-namespace-packages <dir>` run per directory (a single run over `tests/` stops on `Duplicate module named "conftest"`, as `rules/coding.md:94` says): `tests/agent` 1097 errors, `tests/mcp_servers` 557, `tests/rag` 331, `tests/shared` 175, `tests/db` 104, `tests/integration` 49, `tests/tools` 30, `tests/audit_store` 24, and 0 for `tests/deploy`, `tests/docs`, `tests/eventbus`; about 2,370 in total. The Issue's three files hold 23 errors: `tests/rag/ingestion/test_chunk_splitter.py` 20, `tests/rag/test_rag_stages.py` 2, `tests/conftest.py` 1 (12 `assignment`, 9 `arg-type`, 1 `index`, 1 `var-annotated`). The Issue named three places that quote the invocation; five more exist (`tox.ini`, `pyproject.toml`, `tools/_validation_gate_toolchain.py`, `skills/python-lint-typecheck/workflow.md`, `rules/coding.md`).

## Reason for Change
A type gate that skips most test code lets errors accumulate; starting with the clean and nearly clean parts stops the backlog from growing there at no cost.

## Implementation Intent
Fix the 23 errors with real types (annotated containers, narrowing, `cast` where a fixture is genuinely loose), then change the invocation to `scripts/ tests/eventbus tools tests/deploy tests/docs tests/conftest.py tests/rag/ingestion/test_chunk_splitter.py tests/rag/test_rag_stages.py` in all six places and update the scope text. A probe run with exactly that argument list reported only the 23 errors in the three files and no `conftest` clash (checked in Step 2). Path B: ten files, CI and the pre-commit gate change; procedure route. The remaining directories become one follow-up per directory, ordered by count, after this lands.

## Requirements
- `REQ-001`: `uv run mypy --no-namespace-packages --no-incremental` over the extended scope reports no error, with no `type: ignore` added in the three test files.
- `REQ-002`: The extended scope is stated identically in `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` (`files`), `tools/_validation_gate_toolchain.py`, `rules/toolchain.md`, `skills/python-lint-typecheck/workflow.md` and `rules/coding.md`.
- `REQ-003`: The three test files keep their behavior: their tests pass unchanged in count.
- `REQ-004`: `rules/toolchain.md` records the owner decision (extend in steps), the per-directory backlog measured in Step 2 and the remaining extension order, so the next step starts from the counts.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B
**Implementation route**: procedure

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/rag/ingestion/test_chunk_splitter.py` | Fix 20 errors: `_merge_ja_sentence_pairs` argument types, 11 `list[Never]` assignments, one `var-annotated`, four `object` arguments. | The errors block the gate extension. | REQ-001, REQ-003; AC-1, AC-2 | `uv run mypy` on the file, 20 errors (checked in Step 2) | itself | Verified |
| `tests/rag/test_rag_stages.py` | Fix the `index` error at the `object` subscript and the `RawHit` `title: str \| None` argument. | Same. | REQ-001, REQ-003; AC-1, AC-2 | `uv run mypy` on the file, 2 errors (checked in Step 2) | itself | Verified |
| `tests/conftest.py` | Fix the one `assignment` error at `:411`. | Same; fixture shared by every test, so the change must keep runtime behavior. | REQ-001, REQ-003; AC-1, AC-2 | `uv run mypy` on the file, 1 error (checked in Step 2) | `tests/` suite | Verified |
| `.github/workflows/ci.yml` | Append the new scope to the Type check step. | The CI gate is where the extension takes effect. | REQ-002; AC-3 | `.github/workflows/ci.yml:27` | N/A: workflow file | Verified |
| `tox.ini` | Append the new scope to the `typecheck` command. | Same invocation, local. | REQ-002; AC-3 | `tox.ini:30` | N/A | Verified |
| `pyproject.toml` | Extend `files` in `[tool.mypy]`, which the pre-commit hook and a bare `mypy` use. | The pre-commit hook passes no paths. | REQ-002; AC-3 | `pyproject.toml:131`; `.pre-commit-config.yaml:18-24` | N/A | Verified |
| `tools/_validation_gate_toolchain.py` | Extend the mypy `Gate` command tuple. | The local validation gate must equal CI. | REQ-002; AC-3 | `tools/_validation_gate_toolchain.py:54-68` | `tests/tools/test_run_validation_gates.py` | Verified |
| `rules/toolchain.md` | Update the invocation (`:26`) and the scope sentence; add the measured per-directory backlog and the order of the next steps. | The rule and the owner decision live here. | REQ-002, REQ-004; AC-3, AC-4 | `rules/toolchain.md:24-30` | `tools/run_validation_gates.py` docs checks | Verified |
| `skills/python-lint-typecheck/workflow.md` | Update the three mentions of the scope and the commands at `:38,43,55,173`. | The skill quotes the old invocation. | REQ-002; AC-3 | `skills/python-lint-typecheck/workflow.md:38-55,170-174` | docs checks | Verified |
| `rules/coding.md` | Update the scope statement in Suppression governance (`:94`). | The rule names the old scope and must match. | REQ-002; AC-3 | `rules/coding.md:94` | docs checks | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `.pre-commit-config.yaml` | Read-only: the mypy hook passes no paths, so it follows `pyproject.toml` `files`. | REQ-002 |
| `tests/tools/test_run_validation_gates.py` | Read-only: asserts the `mypy` gate exists (`:170`); it does not pin the argument list. | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-001): `uv run mypy --no-namespace-packages --no-incremental scripts/ tests/eventbus tools tests/deploy tests/docs tests/conftest.py tests/rag/ingestion/test_chunk_splitter.py tests/rag/test_rag_stages.py` reports `Success: no issues found` (baseline: `Found 23 errors in 3 files`), and `rg -n 'type: ignore' <the three test files>` shows no added line (compare with `git diff`).
- `AC-2` (REQ-003): `uv run pytest tests/rag/ingestion/test_chunk_splitter.py tests/rag/test_rag_stages.py -q -n logical` passes with 205 tests (baseline 205 passed) and the full `uv run pytest tests/ -q -n logical` result is unchanged from the pre-change run.
- `AC-3` (REQ-002): `rg -n 'scripts/ tests/eventbus tools' .github tox.ini pyproject.toml tools rules skills` reports only places that now carry the extended list (no remaining old invocation), and `uv run python tools/run_validation_gates.py` passes.
- `AC-4` (REQ-004): `rules/toolchain.md` lists the eight directories with their error counts and a stated order for the next steps.

## Tests
No new test file: the gate is the test. `tests/tools/test_run_validation_gates.py` keeps passing (`REQ-002`); if the argument list is not pinned there, none is added because the gate run itself (`AC-3`) exercises it.

## Documentation Impact
`rules/toolchain.md`, `skills/python-lint-typecheck/workflow.md` and `rules/coding.md` change (`REQ-002`, `REQ-004`); the generated tool registry is unaffected (`tools/TOOL_DESCRIPTIONS.md` does not quote the invocation, checked with `rg` in Step 2).

## Assumptions
- Test-code type errors can be fixed with annotations and narrowing; no `type: ignore` is needed (the Issue's constraint). If one proves unavoidable it gets the em-dash justification form and a note in the implementation result.
- Adding `tests/conftest.py` explicitly is safe: the probe run over the full list reported no `conftest` clash; `tests/eventbus/conftest.py`, if any, is not in this list as a separate module name clash.
- Overlap judgment (Step 8b): the Plan allowhold001 also edits `rules/coding.md`, in the held-class sentence at `:42`; this Plan edits the mypy scope sentence at `:94`. The two edits touch different sentences and are compatible in either order; whichever is implemented second re-reads the file first.
- CI runtime grows by a few seconds: the probe run checked 702 source files against 699 before (measured file count; timing not measured).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether any of the 23 errors needs a runtime-visible change (for example in the `tests/conftest.py:411` fixture). | Not read in detail at plan time; counts and error kinds only. | Recommended and adopted: type-only changes (annotations, `cast`, narrowing); if a fix would change a value, stop and report. Not blocking. | False |
| UNK-02 | Whether to add `tests/audit_store` (24) and `tests/tools` (30) in this step. | Owner preference on step size. | Recommended and adopted: not in this step; each is a one-directory follow-up after its errors are fixed, so a failing CI points at one change. Not blocking. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Low: one test module; types only | 10 commits | N/A | none |
| `tests/rag/test_rag_stages.py` | Modify | Low: one test module | 11 commits | N/A | none |
| `tests/conftest.py` | Modify | High: root conftest loaded by every test | 13 commits | N/A | none |
| `.github/workflows/ci.yml` | Modify | Medium: every push runs it | 4 commits | N/A | none |
| `tox.ini` | Modify | Low | 0 commits | N/A | none |
| `pyproject.toml` | Modify | Medium: also drives the pre-commit hook | 15 commits | N/A | none |
| `tools/_validation_gate_toolchain.py` | Modify | Medium: defines the local gate set | 1 commit | N/A | none: `tools/` is not deployed |
| `rules/toolchain.md` | Modify | Low: rule text | 23 commits | N/A | none |
| `skills/python-lint-typecheck/workflow.md` | Modify | Low: skill text | 6 commits | N/A | none |
| `rules/coding.md` | Modify | Low: rule text | 8 commits | N/A | none |

## Design
1. Fix first, widen second: the gate edit must land in the same commit sequence as the fixes, otherwise CI is red in between.
2. The invocation lists explicit files for the three fixed modules because their directories (`tests/rag`) still hold about 330 errors; directories join the list only when clean.
3. `pyproject.toml` `files` mirrors the CI list so the pre-commit hook (which passes no paths) checks the same set.
4. Error-fix approach per kind: `list[Never]` gets an explicit element type at the empty-list site; `object` arguments get a narrowed or cast value; `var-annotated` gets an annotation; fixtures keep their runtime values.
5. The backlog is recorded, not fixed: each remaining directory becomes its own Issue in count order (`tests/audit_store`, `tests/tools`, `tests/integration`, `tests/db`, `tests/shared`, `tests/rag`, `tests/mcp_servers`, `tests/agent`).
6. Step 2 corrections to the Issue: five more places quote the invocation; the whole-`tests/` total was unknown in the Issue and is about 2,370.
7. No other open Plan targets these files (`check_plan_target_overlaps.py` reports none); no `scripts/` file changes, so there is no deploy impact.

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [ ] Re-measure the 23 errors by file and kind with the CI flags (REQ-001; `tests/rag/ingestion/test_chunk_splitter.py`, `tests/rag/test_rag_stages.py`, `tests/conftest.py`)
2. **Phase 2: Core Logic Implementation**
   - [ ] Fix the 20 errors with types only (REQ-001, REQ-003; `tests/rag/ingestion/test_chunk_splitter.py`)
   - [ ] Fix the 2 errors (REQ-001, REQ-003; `tests/rag/test_rag_stages.py`)
   - [ ] Fix the 1 error without changing the fixture value (REQ-001, REQ-003; `tests/conftest.py`)
   - [ ] Extend the invocation in the six places (REQ-002; `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml`, `tools/_validation_gate_toolchain.py`, `rules/toolchain.md`, `skills/python-lint-typecheck/workflow.md`)
   - [ ] Update the scope statement and record the backlog (REQ-002, REQ-004; `rules/coding.md`, `rules/toolchain.md`)
3. **Phase 3: Deployment & Verification**
   - [ ] Run the extended mypy command, the three-file pytest, the full `tests/` run, and the standard validation gates; no deploy: no `scripts/` file changes (REQ-001, REQ-002, REQ-003, REQ-004; all ten target files)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| extended scope | Static | `uv run mypy --no-namespace-packages --no-incremental scripts/ tests/eventbus tools tests/deploy tests/docs tests/conftest.py tests/rag/ingestion/test_chunk_splitter.py tests/rag/test_rag_stages.py` | no issues | 23 errors in 3 files (2026-12-25) |
| three test files | Unit | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py tests/rag/test_rag_stages.py -q -n logical` | 205 passed | 205 passed |
| `tests/` | Suite | `uv run pytest tests/ -q -n logical` (the root conftest is shared) | same result as before the change | not measured at plan time (unknown) |
| invocation text | Content | `rg -n 'scripts/ tests/eventbus tools' .github tox.ini pyproject.toml tools rules skills` | no old invocation left | old invocation in 7 files |
| gate set | Gate | `uv run python tools/run_validation_gates.py` | pass | pass at HEAD |
| diff-cover baseline (Step 5 record) | N/A: no `scripts/` Python target | `rules/toolchain.md` section 7 applies to `scripts/` rows | N/A | N/A: no scripts/ Python target |

## Risks
- **Risk**: a type fix changes test behavior, especially in the root `conftest.py` → **Mitigation**: type-only edits; the full `tests/` run is compared before and after; stop and report if a value would change
- **Risk**: CI turns red between the fix commits and the gate commit → **Mitigation**: the Plan orders the fixes before the gate edit and the gate edit lands in the same push
- **Risk**: the gate edit is repeated in six places and drifts → **Mitigation**: `AC-3` greps for the old invocation; the validation-gate definition and CI are checked by the same command
- **Risk**: the explicit-file list becomes noisy as directories join → **Mitigation**: each follow-up replaces file entries with its directory once clean; recorded in `rules/toolchain.md`

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-measure the 23 errors (the three test files) | Completed | 20261225-202849 | 20261225-202849 |  |
| 2 | Fix `tests/rag/ingestion/test_chunk_splitter.py` | Completed | — | 20261225-202838 |  |
| 3 | Fix `tests/rag/test_rag_stages.py` | Completed | 20261225-202849 | 20261225-202849 |  |
| 4 | Fix `tests/conftest.py` | Completed | 20261225-202854 | 20261225-202854 |  |
| 5 | Extend the invocation in six places (config, gate definition, rule and skill text) | Completed | 20261225-202854 | 20261225-202854 |  |
| 6 | Update the scope text and record the backlog (`rules/coding.md`, `rules/toolchain.md`) | Completed | 20261225-202854 | 20261225-202854 |  |
| 7 | Run the verification and gates (all ten target files) | Completed | 20261225-202854 | 20261225-202854 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-201311_01_tests_rag_ingestion_test_chunk_splitter.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261225-201311_02_tests_rag_test_rag_stages.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261225-201311_03_tests_conftest.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261225-201311_04_.github_workflows_ci.yml.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-201311_05_tox.ini.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-201311_06_pyproject.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-201311_07_tools__validation_gate_toolchain.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-201311_08_rules_toolchain.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-201311_09_skills_python-lint-typecheck_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-201311_10_rules_coding.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-164932_testmypy001_test-files-outside-mypy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-25
- **Evidence revision**: eadadb91c1fd67a40353a5af16f3cdc8453f2eed
- **Related target files**: `tests/conftest.py`, `tests/rag/ingestion/test_chunk_splitter.py`, `tests/rag/test_rag_stages.py`, `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml`, `tools/_validation_gate_toolchain.py`, `rules/toolchain.md`, `skills/python-lint-typecheck/workflow.md`, `rules/coding.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem; mypy runs per file in Step 2 | the three test files | Phase 1, Phase 2 steps 1-3 | AC-1 | Validation plan row 1 | Explicit in issue |
| REQ-002 | Issue Required Changes bullet 3; Step 2 found five more places | gate configuration and the rule and skill text | Phase 2 steps 4-5 | AC-3 | Validation plan rows 4, 5 | Confirmed by repository evidence |
| REQ-003 | Issue Constraints | the three test files | Phase 2 steps 1-3 | AC-2 | Validation plan rows 2, 3 | Derived from confirmed evidence |
| REQ-004 | Issue Required Changes bullets 1 and 2 | `rules/toolchain.md` | Phase 2 step 5 | AC-4 | Validation plan row 4 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-201311 -->
