## Goal
- Add a spec-driven generator that writes a Plan's implementation procedures from one Markdown spec, make `finalize_procedures.py` print the exact marker command for ambiguous new symbols, and name the existing batch tools where the workflows need them.

## Priority
Medium

## Scope
- **In-Scope**: `tools/generate_procedures_from_spec.py` with whole-spec validation against the Plan's frozen rows, the shared pass timestamp, filled Traceability fields, `--dry-run`, and post-write checks; the printed `mark` command in `finalize_procedures.py`; the tool-description rows; two size-neutral pointer edits in the skill workflows.
- **Out-of-Scope**: changing `templates/implementation-procedure.md`; generating procedure content from a Plan automatically; changing `generate_workitem.py`, `mark_procedure_new_symbols.py`, or the batch close tools; the other `finalize_procedures.py` change (the toolwf001 Plan).
- **Dependencies**: Sequencing: the toolwf001 Plan also edits `tools/finalize_procedures.py` and `tests/tools/test_finalize_procedures.py` (a different function: the release-unit check); this Plan lands after it. The gitrename001 and planfin001 Plans edit other rows of `tools/TOOL_DESCRIPTIONS.md` (compatible).
  - **Depends on**: plans/done/20261211-105248_toolwf001_close-plan-work-items.md | phase all | both Plans edit `tools/finalize_procedures.py` and its test, so the toolwf001 change lands first

## Background
- Twelve procedures were written on 2026-12-11 with four scratch generator scripts around one shared section builder; `generate_workitem.py --kind implementation-procedure` (and its `--all-rows` mode) writes only the empty skeleton.
- `finalize_procedures.py` classifies each missing symbol of a procedure as created, not a symbol, or ambiguous; `--apply` marks the created ones with `(new)` and un-backticks the not-symbols (`apply_actions`, lines 172-181), while an ambiguous name stays `report only`. The ambiguous new test names of the session were marked by hand with `sed`.
- `tools/mark_procedure_new_symbols.py mark PATH... --symbols A,B` exists for exactly that and is not named in the `finalize_procedures` output.
- `generate_issue_batch.py` is a Markdown-spec generator with an HTML-comment delimiter, whole-spec validation, one clock read, and `--dry-run`; `generate_repeated_procedures.py` writes rows with an identical responsibility from one body template.
- The batch close tools `build_batch_close_records.py` and `set_step_status_batch.py` exist and `skills/code-implementation/workflow-edge.md` Batch mode describes them; `uv run python tools/find_tool.py batch` lists them. Twelve `set-step-status` calls were issued in a loop instead.
- The two skill workflow files are at their size ceilings: `skills/plan-to-implementation-procedure/workflow.md` has 3 B of headroom and `skills/code-implementation/workflow.md` has 9 B.

## Problem
Procedure generation, marker insertion, and batch closing are each possible with existing pieces, but nothing connects them, so the executor rebuilds the glue for every Plan.

## Reason for Change
The work is repeated for every Plan (four Plans needed 12 documents in one batch), which `AGENTS.md` Global Rule 7 says to turn into a tool.

## Implementation Intent
Follow the `generate_issue_batch.py` design: one Markdown spec, one block per target row, whole-spec validation before any write, then the documents with the Plan's pass timestamp and the Traceability fields filled from the Plan. Reuse the helpers of `generate_workitem.py` by import. For the marker hint, print the exact existing command rather than guessing a classification.

## Requirements
- `REQ-001`: `generate_procedures_from_spec.py SPEC --plan PLAN [--dry-run]` MUST read blocks starting with `<!-- procedure: {seq} {target_file_path} -->` followed by a procedure document in the `templates/implementation-procedure.md` shape, MUST validate every block against the Plan's frozen `Implementation Target Files` (a block's `seq` and path equal a row; no duplicate or unknown seq) before any write, and MUST write `implementations/{timestamp}_{seq}_{target_file_slug}.md` with the pass timestamp of `find_or_record_pass_timestamp`.
- `REQ-002`: Each written document MUST have its `Source plan`, `Source issue`, `Generated at`, and `Related target files` Traceability bullets set from the Plan and the allocated timestamp; an existing output path MUST be refused before any write; after the writes the tool MUST run `check_workitem_structure.py` and `detect_stale_references.py` over the created files and print their reports, exiting 1 on findings.
- `REQ-003`: A spec that fails validation MUST write nothing, and `--dry-run` MUST print the planned paths and write nothing.
- `REQ-004`: For each name that `finalize_procedures.py` classifies as ambiguous, its output MUST include the exact `uv run python tools/mark_procedure_new_symbols.py mark <doc> --symbols <names>` command; classifications and `--apply` behavior MUST NOT change.
- `REQ-005`: `tools/TOOL_DESCRIPTIONS.md` MUST carry the new row and the updated `finalize_procedures.py` row, and the two skill workflow files MUST name the generator and the batch close tools without exceeding their recorded sizes.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/tools/test_generate_procedures_from_spec.py` | New file: fixtures for the spec parser, the whole-spec validation, the output naming and shared timestamp, the filled Traceability fields, and a spec that fails validation and writes nothing | No test exists; the tool is new | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | New file; its directory `tests/tools/` exists; the batch precedent `tests/tools/test_generate_issue_batch.py` exists (checked in Step 3) | `tests/tools/test_generate_procedures_from_spec.py` | Verified |
| `tools/generate_procedures_from_spec.py` | New file: read one Markdown spec of procedure blocks, validate it against the Plan, and write the documents with the pass timestamp | Twelve procedures were written with four ad hoc scripts; no repository tool takes procedure bodies | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `generate_workitem.py` already offers `find_or_record_pass_timestamp`, `implementation_procedure_output_path`, `check_collision`, and `GenerationError` (lines 233-309), and `generate_issue_batch.py` is the spec-driven precedent (checked in Step 2) | `tests/tools/test_generate_procedures_from_spec.py` | Verified |
| `tests/tools/test_finalize_procedures.py` | Add a fixture: an ambiguous missing symbol prints the exact `mark_procedure_new_symbols.py mark` command | No test covers the printed hint | REQ-004; AC-4 | `_classify_document` prints `suggested:` per name (lines 216-223) (checked in Step 2) | `tests/tools/test_finalize_procedures.py` | Verified |
| `tools/finalize_procedures.py` | Print the exact `mark` command for names classified as ambiguous | Ambiguous names stay `report only` and the executor typed the markers by hand with `sed` | REQ-004; AC-4 | `classify_symbol` and `ACTIONS` (lines 157-170); `--apply` already marks `created` names; size 10682 bytes (checked in Step 2) | `tests/tools/test_finalize_procedures.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Add one row for the generator and update the `finalize_procedures.py` row | `check_tool_descriptions_sync.py` requires a row for every tool | REQ-005; AC-5 | Existing rows of the batch tools (checked in Step 3) | N/A: documentation-only | Verified |
| `skills/plan-to-implementation-procedure/workflow.md` | Name the new generator in the Toolchain list without increasing the file size | Step 3c names `generate_workitem.py` and `generate_repeated_procedures.py` only | REQ-005; AC-6 | Toolchain bullets at lines 44-51; `check_skill_size.py --headroom` reports 33729 B against a 33732 B ceiling, headroom 3 B (checked in Step 2) | N/A: instruction file; checked by the skill size and reference checkers | Verified |
| `skills/code-implementation/workflow.md` | Name the batch close tools (`build_batch_close_records.py`, `set_step_status_batch.py`) in Step 7 without increasing the file size | Step 7 prefers `close_procedures_batch.py` and does not name the status batch tools the plan-batch section needs | REQ-005; AC-6 | `check_skill_size.py --headroom` reports 41462 B against a 41471 B ceiling, headroom 9 B; `skills/code-implementation/workflow-edge.md` Batch mode names the tools (checked in Step 2) | N/A: instruction file; checked by the skill size and reference checkers | Verified |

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
| `tools/generate_workitem.py` | Provides the naming, pass-timestamp, collision, and error helpers the generator imports; read, never edited (28059 bytes against the gate) | REQ-001 |
| `tools/generate_issue_batch.py` | The spec-driven precedent: Markdown blocks with an HTML-comment delimiter, whole-spec validation before any write, `--dry-run` | REQ-001 |
| `tools/mark_procedure_new_symbols.py` | Owns the `mark` command whose invocation `finalize_procedures` prints | REQ-004 |
| `templates/implementation-procedure.md` | Defines the sections the generated documents must carry | REQ-001 |
| `tools/check_workitem_structure.py` | Run by the generator over the created files | REQ-002 |
| `tools/detect_stale_references.py` | Run by the generator over the created files | REQ-002 |
| `skills/code-implementation/workflow-edge.md` | Describes the batch close tools the Step 7 pointer names | REQ-005 |

## Acceptance Criteria
- AC-1 (REQ-001): a spec of N blocks for a frozen Plan of N rows produces N documents named by the pass timestamp, `seq`, and target slug; a block with a wrong path or seq is refused.
- AC-2 (REQ-002): each created document passes `check_workitem_structure.py` and carries the Plan's `Source issue` and `Source plan`; an existing path is refused with nothing written.
- AC-3 (REQ-003): an invalid spec and `--dry-run` write nothing.
- AC-4 (REQ-004): an ambiguous symbol of a stale report prints the exact `mark` command; the `--apply` result is unchanged for existing fixtures.
- AC-5 (REQ-005): `uv run python tools/check_tool_descriptions_sync.py` passes and both rows exist.
- AC-6 (REQ-005): `uv run python tools/check_skill_size.py --headroom` reports no regression for both skill files.
- AC-7: ruff, mypy, bandit pass on the changed tools; the new tool passes the new-tool sequence of `routing.md`.

## Tests
- `REQ-001` to `REQ-003`: fixtures in the new test module following `tests/tools/test_generate_issue_batch.py`, including a Plan fixture with frozen rows.
- `REQ-004`: a fixture in `tests/tools/test_finalize_procedures.py`.
- Mutation check: remove the whole-spec validation and the hint, one at a time, and confirm their fixtures fail.
- Smoke run: write a spec for a copy of a live Plan and compare the documents with the structure checker.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` (new row, changed row) and one sentence each in the two skill workflows (REQ-005). No `docs/*.md` change.

## Assumptions
- The spec delimiter and validation style follow `generate_issue_batch.py`; the Markdown form is chosen because that tool is the in-repo precedent (the Issue left the format open: UNK-01).
- The generator imports helpers from `tools/generate_workitem.py` (28059 bytes, not edited), as `generate_issue_batch.py` does.
- A companion test row (Step 3c of the procedure workflow) has no document of its own; the spec carries blocks only for rows that get a document, and the validation checks that against the Plan's rows (`tools/check_plan_target_rows.py` logic is reused if importable, otherwise the rule is stated in the tool's help).
- Both skill edits replace words of the same file so the net size does not grow; the implementation measures with `check_skill_size.py`.
- Compatible overlap on `tools/TOOL_DESCRIPTIONS.md` with the toolwf001, gitrename001, and planfin001 Plans: each edits other rows; re-read the file before editing. The toolwf001 Plan lands first because of `tools/finalize_procedures.py`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Spec format: Markdown as in `generate_issue_batch.py` or JSON | No maintainer statement | Proceed with Markdown; amend the Plan if another form is chosen | False |
| UNK-02 | Whether the companion-test rule can be reused by import or must be restated | `check_plan_target_rows.py` internals not read in full | Resolve during the first implementation step; either way the validation outcome is the same | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/tools/test_generate_procedures_from_spec.py` | Create | Low: new test module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tools/generate_procedures_from_spec.py` | Create | Low: new tool, no existing caller | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `tests/tools/test_finalize_procedures.py` | Modify | Low | 133 | High (100% single author) | not applicable (rsynced) |
| `tools/finalize_procedures.py` | Modify | Medium: run for every Plan's procedures | 19 | High (98% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 27 | High (99% single author) | not applicable (not rsynced) |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify | Medium: instruction file at its size ceiling | CH6 | BF6 | not applicable (not rsynced) |
| `skills/code-implementation/workflow.md` | Modify | Medium: instruction file at its size ceiling | CH7 | BF7 | not applicable (not rsynced) |

## Design
- Path B (7 target files, two new files), decided in Step 3. Architecture: the new tool imports `tools._atomic_write`, `tools.generate_workitem`, `tools._workitem_fields`, and runs `check_workitem_structure.py` and `detect_stale_references.py` through `tools._inprocess_checks.run_checker`; no `scripts/` module and no import cycle. `lint-imports` does not apply to `tools/`.
- Spec shape: `<!-- procedure: 01 tools/example.py -->` then the document. The tool parses the Plan's `Implementation Target Files` with the same helpers `generate_workitem.extract_target_file_rows` uses, checks every block, allocates the pass timestamp, rewrites only the Traceability bullets listed in REQ-002, writes atomically, then runs the two checkers.
- Marker hint: in `_classify_document`, after printing the suggestion for an ambiguous name, print one `mark` command listing all ambiguous names of that document.
- Pointers: one line each in the Toolchain list of `skills/plan-to-implementation-procedure/workflow.md` and in Step 7 of `skills/code-implementation/workflow.md`, offset inside the same files (headroom 3 B and 9 B).
- Sizes: `tools/finalize_procedures.py` 10682 bytes; the new tool is expected near 10 KB, far below the 32768-byte gate; `generate_workitem.py` is not edited.
- Consumer scan: no symbol is renamed or removed; the new module has no callers yet. Predictable fallout: `check_tool_descriptions_sync.py` needs the new row (row 5); two instruction files have no headroom (rows 6 and 7).
- Python quality baseline: measured for the new tool at implementation start; diff-cover `N/A: no scripts/ change`.

## Implementation steps
1. **Phase 1: Generator fixtures**
   - [ ] Add the spec, validation, naming, and no-write-on-failure fixtures (REQ-001, REQ-002, REQ-003; `tests/tools/test_generate_procedures_from_spec.py`)
2. **Phase 2: Generator**
   - [ ] Implement the spec reader, the whole-spec validation against the Plan's frozen rows, the writer, and the post-write checks (REQ-001, REQ-002, REQ-003; `tools/generate_procedures_from_spec.py`)
3. **Phase 3: Marker hint fixture**
   - [ ] Add the ambiguous-symbol hint fixture (REQ-004; `tests/tools/test_finalize_procedures.py`)
4. **Phase 4: Marker hint**
   - [ ] Print the `mark` command for ambiguous names (REQ-004; `tools/finalize_procedures.py`)
5. **Phase 5: Tool descriptions**
   - [ ] Add the new row and update the `finalize_procedures.py` row (REQ-005; `tools/TOOL_DESCRIPTIONS.md`)
6. **Phase 6: Plan workflow pointer**
   - [ ] Name the generator in the Toolchain list, size-neutrally (REQ-005; `skills/plan-to-implementation-procedure/workflow.md`)
7. **Phase 7: Code workflow pointer**
   - [ ] Name the batch close tools in Step 7, size-neutrally (REQ-005; `skills/code-implementation/workflow.md`)
8. **Phase 8: Verification**
   - [ ] Run the new tests, the new-tool sequence of `routing.md` on the generator, `uv run python tools/check_skill_size.py --headroom` for both skill files, a smoke run on a copy of a live Plan's spec, and `uv run python tools/run_validation_gates.py` (REQ-001 to REQ-005; `tools/generate_procedures_from_spec.py`, `tools/finalize_procedures.py`). No file under `scripts/` or `config/` changes, so no deploy step is required.

### Release units
**Unit**: spec-generator | **Phases**: 1, 2 | **Reason**: the Phase 1 fixtures fail until the Phase 2 tool exists.
**Unit**: marker-hint | **Phases**: 3, 4 | **Reason**: the Phase 3 fixture fails until Phase 4 lands.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/generate_procedures_from_spec.py` | Unit | `uv run pytest tests/tools/test_generate_procedures_from_spec.py -q` | New fixtures fail before Phase 2, pass after |
| `tools/finalize_procedures.py` | Unit | `uv run pytest tests/tools/test_finalize_procedures.py -q` | New fixture fails before Phase 4, passes after |
| The two tools | Lint, type, security, size | `uv run ruff check`, `uv run mypy`, `uv run bandit` on each file; `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`; `uv run python tools/check_tool_descriptions_sync.py` | No findings |
| Two skill files | Size | `uv run python tools/check_skill_size.py --headroom skills/plan-to-implementation-procedure/workflow.md skills/code-implementation/workflow.md` | No regression |
| Whole change | Gate runner | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: the generator writes documents that disagree with the Plan → **Mitigation**: whole-spec validation against the frozen rows before any write, and the structure and stale checks run afterwards.
- **Risk**: a skill edit grows past the ceiling (headroom 3 B and 9 B) → **Mitigation**: net-zero edits measured with `check_skill_size.py`; if a sentence cannot fit, drop the pointer and keep the tool-description row.
- **Risk**: the generator duplicates `generate_workitem.py --all-rows` → **Mitigation**: it adds only what that mode lacks (bodies from a spec); the skeleton path is unchanged.
- **Risk**: the `finalize_procedures.py` edits collide with the toolwf001 change → **Mitigation**: the Plan depends on it and edits a different function.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Add the generator fixtures in `tests/tools/test_generate_procedures_from_spec.py` | Completed | — | 20261211-125532 |  |
| 2 | Implement `tools/generate_procedures_from_spec.py` | Completed | — | 20261211-125532 |  |
| 3 | Add the marker-hint fixture in `tests/tools/test_finalize_procedures.py` | Completed | — | 20261211-125532 |  |
| 4 | Print the `mark` command in `tools/finalize_procedures.py` | Completed | — | 20261211-125532 |  |
| 5 | Update `tools/TOOL_DESCRIPTIONS.md` | Completed | — | 20261211-125532 |  |
| 6 | Add the pointer in `skills/plan-to-implementation-procedure/workflow.md`, size-neutrally | Completed | — | 20261211-125532 |  |
| 7 | Add the pointer in `skills/code-implementation/workflow.md`, size-neutrally | Completed | — | 20261211-125532 |  |
| 8 | Verification: tests, new-tool sequence, skill sizes, validation gates | Completed | — | 20261211-125554 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-111509_01_tests_tools_test_generate_procedures_from_spec.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-111509_02_tools_generate_procedures_from_spec.py.md | 2,8 | Procedure | Completed | — | — |
| implementations/20261211-111509_03_tests_tools_test_finalize_procedures.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261211-111509_04_tools_finalize_procedures.py.md | 4,8 | Procedure | Completed | — | — |
| implementations/20261211-111509_05_tools_TOOL_DESCRIPTIONS.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-111509_06_skills_plan-to-implementation-procedure_workflow.md.md | 6 | Procedure | Completed | — | — |
| implementations/20261211-111509_07_skills_code-implementation_workflow.md.md | 7 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261211-104224_procspec001_spec-driven-procedures.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-105649
- **Evidence revision**: 836584277e06dd899e5a89b9e9226d0665fc19ac
- **Related target files**: `tests/tools/test_generate_procedures_from_spec.py`, `tools/generate_procedures_from_spec.py`, `tests/tools/test_finalize_procedures.py`, `tools/finalize_procedures.py`, `tools/TOOL_DESCRIPTIONS.md`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/code-implementation/workflow.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes 1; Background (four scratch generators) | `tests/tools/test_generate_procedures_from_spec.py` | 1 | AC-1, AC-2, AC-3 | Spec and validation fixtures; mutation check | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria 1; Required Changes 1 | `tests/tools/test_generate_procedures_from_spec.py` | 1 | AC-1, AC-2, AC-3 | Traceability and structure fixtures | Explicit in issue |
| REQ-003 | Issue Required Changes 4 | `tests/tools/test_generate_procedures_from_spec.py` | 1 | AC-1, AC-2, AC-3 | No-write fixtures | Explicit in issue |
| REQ-001 | Issue Required Changes 1; Background (four scratch generators) | `tools/generate_procedures_from_spec.py` | 2, 8 | AC-1, AC-2, AC-3 | Spec and validation fixtures; mutation check | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria 1; Required Changes 1 | `tools/generate_procedures_from_spec.py` | 2, 8 | AC-1, AC-2, AC-3 | Traceability and structure fixtures | Explicit in issue |
| REQ-003 | Issue Required Changes 4 | `tools/generate_procedures_from_spec.py` | 2, 8 | AC-1, AC-2, AC-3 | No-write fixtures | Explicit in issue |
| REQ-004 | Issue Required Changes 2; Background (finalize_procedures ambiguous class) | `tests/tools/test_finalize_procedures.py` | 3 | AC-4 | Ambiguous-symbol hint fixture | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes 2; Background (finalize_procedures ambiguous class) | `tools/finalize_procedures.py` | 4, 8 | AC-4 | Ambiguous-symbol hint fixture | Confirmed by repository evidence |
| REQ-005 | Issue Required Changes 3; Constraints (skill size) | `tools/TOOL_DESCRIPTIONS.md` | 5 | AC-5 | `check_tool_descriptions_sync.py`; `check_skill_size.py --headroom` | Confirmed by repository evidence |
| REQ-005 | Issue Required Changes 3; Constraints (skill size) | `skills/plan-to-implementation-procedure/workflow.md` | 6 | AC-6 | `check_tool_descriptions_sync.py`; `check_skill_size.py --headroom` | Confirmed by repository evidence |
| REQ-005 | Issue Required Changes 3; Constraints (skill size) | `skills/code-implementation/workflow.md` | 7 | AC-6 | `check_tool_descriptions_sync.py`; `check_skill_size.py --headroom` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-111509 -->
