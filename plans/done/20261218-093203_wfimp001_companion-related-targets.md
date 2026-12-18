## Goal
- Make `tools/generate_procedures_from_spec.py` write `Related target files` as the block's target followed by each path of its `### Companion test files` section, so a generated procedure with companions passes `tools/check_workitem_traceability.py` without a manual edit.

## Priority
High

## Scope
- **In-Scope**: `render_document` derives the companion paths from the block body and writes them after the target; unit tests for two companions, one companion, and none; the module docstring and the two `tools/TOOL_DESCRIPTIONS.md` rows that describe the `Related target files` bullet.
- **Out-of-Scope**: changing the traceability checker or its contract; changing `templates/implementation-procedure.md`; fixing already generated documents; any other generator (see UNK-01).
- **Dependencies**: Sibling issues release-unit-autofill (wfimp004) and spec-shared-defaults (wfimp008) also edit this generator; this Plan lands first because it is the smallest and fixes a failing case. Finalize-hook-parity (wfimp002) is related: it closes the gap that let this defect pass the finalize step. None of them is a prerequisite of this Plan, so no ordering bullet is recorded.

## Background
- The flowrev batch (2026-12-17) generated 102 procedure documents for 20 plans. `render_document` rewrites four Traceability bullets and sets `Related target files` to the block's own path only. The checker requires the target first and every companion for a document that has a `### Companion test files` section. 16 documents with companions passed `finalize_procedures.py`, were rejected by the `workitem-traceability` pre-commit hook, and were corrected by hand.

## Problem
- The generator cannot produce a document that the repository's own checker accepts when the block has companions. The failure appears only at commit time and forces a manual edit per document.

## Reason for Change
- Removes a recurring manual fix and a late commit failure for every Plan that has companion test rows.

## Implementation Intent
- In `render_document`, read the companion paths from `block.body` with the checker's existing `extract_companion_files` and write `` `target`, `companion1`, ... `` in section order. When the body has no companion section the extractor returns an empty list and the value stays `` `target` ``, so the output is byte-identical to the current behavior. The checker is not changed.

## Requirements
- `REQ-001`: `render_document` writes `Related target files` as the target path followed by each companion path of the block's `### Companion test files` section, in section order, each backticked and comma-separated.
- `REQ-002`: The output for a block without a companion section stays byte-identical to the current output.
- `REQ-003`: Unit tests cover a block with two companions, a block with one companion, and a block with none; the two companion tests fail on the previous behavior, and a generated companion document passes the checker's target-file comparison.
- `REQ-004`: The module docstring of the generator and its rows in `tools/TOOL_DESCRIPTIONS.md` state that `Related target files` lists the target and then the companions.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/generate_procedures_from_spec.py` | Modify `render_document` to build the `Related target files` value from the target and the body's companions; import `extract_companion_files`; update the module docstring | `render_document` sets the value to `` f"`{block.path}`" `` only (line 109), so a companion document fails `find_target_file_mismatches` | `REQ-001`, `REQ-002`, `REQ-004`; AC-1, AC-2, AC-5 | `render_document` at line 103 and the single-path value at line 109; `extract_companion_files` at `tools/check_workitem_traceability.py:262`; the same target-then-companions list format at `tools/generate_workitem.py:361`; the checker's order rule at `tools/check_workitem_traceability.py:547` (checked in Step 2) | `tests/tools/test_generate_procedures_from_spec.py` | Verified |
| `tests/tools/test_generate_procedures_from_spec.py` | Add tests for two companions, one companion, and none, and a checker-acceptance test | The module has no test with a companion section: `_BODY` (line 24) has none and the existing assertion at line 97 covers the single-path form only | `REQ-003`; AC-3, AC-4 | `_BODY` at line 24, `test_traceability_fields_come_from_the_plan` at line 89, fixture `root` at line 62 that stubs `run_checker` (checked in Step 2) | itself | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Update the generator's two rows to say `Related target files` lists the target and then each companion | Row at line 205 says the tool rewrites the `Related target files` bullet and row at line 404 says the four bullets are the only fields it sets; neither describes the companion list | `REQ-004`; AC-5 | The rows at lines 205 and 404 (checked in Step 2); `tools/check_tool_descriptions_sync.py` guards `tools/`↔`TOOL_DESCRIPTIONS.md` drift (`AGENTS.md` Global Rule 9) | `tools/check_tool_descriptions_sync.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_workitem_traceability.py` | Owns `extract_companion_files`, `extract_related_target_files_list`, and the comparison in `find_target_file_mismatches` that the generated output must satisfy | `REQ-001`, `REQ-003` |
| `tools/generate_workitem.py` | `apply_companions` already writes the target-first, comma-separated list; the generator must produce the same format | `REQ-001` |
| `templates/implementation-procedure.md` | States the contract: a document with companions lists the target first, then each companion, comma-separated and backticked | `REQ-001`, `REQ-002` |
| `tools/finalize_procedures.py` | Runs `--plan-coverage` only, which explains why the defect passed finalization | `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`): For a block whose body has a `### Companion test files` section, the generated document's `Related target files` line is the target followed by each companion in section order, backticked and comma-separated.
- AC-2 (`REQ-002`): For a block without that section, the generated document is byte-identical to the output before the change.
- AC-3 (`REQ-003`): A generated companion document yields no `target-file-mismatch` finding from `find_target_file_mismatches`, and `uv run python tools/check_workitem_traceability.py --active-only` reports no new finding.
- AC-4 (`REQ-003`): The two companion tests fail when `render_document` is reverted to the single-path value.
- AC-5 (`REQ-004`): The module docstring and both `tools/TOOL_DESCRIPTIONS.md` rows describe the target-then-companions value, and `uv run python tools/check_tool_descriptions_sync.py` passes.

## Tests
- `REQ-001`, `REQ-003`: a block with two companions asserts the exact `Related target files` line and that `extract_related_target_files_list` returns `[target, companion1, companion2]`.
- `REQ-001`, `REQ-003`: a block with one companion asserts the same for a single companion.
- `REQ-002`: a block with no companion section asserts the line is `` `target` `` and the whole document equals the input body with only the four rewritten bullets.
- `REQ-003`: build a `WorkItemDocument` of kind `implementation` from a generated companion document and assert `find_target_file_mismatches` returns no finding.

## Documentation Impact
- `N/A: no docs/*.md describes this tool`; the only documentation change is the `tools/TOOL_DESCRIPTIONS.md` rows (`REQ-004`). `rg` over the repository found no other description of the generator's `Related target files` output; the skills name the tool without describing that bullet.

## Assumptions
- The body's companion section is the only source of companion paths. A spec author who lists a companion twice, or lists the target as a companion, gets that value written as is; `tools/check_workitem_traceability.py --plan-coverage` (`companion-multi-row`, `companion-not-eligible`) reports such a case, so the generator does not validate it.
- Importing a public function from `tools/check_workitem_traceability.py` is acceptable: other `tools/*.py` files already import from `check_*` modules. This avoids a copy of the extractor and avoids changing the checker (the Issue's constraint).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether another generator has the same single-path assumption. `tools/generate_repeated_procedures.py:151` writes `` `{row.path}` `` and has no companion handling; whether a body template can reach it with a companion section is not established | No run of that tool with a template that holds a `### Companion test files` section | During implementation, report the finding; fix it only through a separate Issue because that file is not a target of this Plan | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/generate_procedures_from_spec.py` | Modify | Low: one function; callers are its own `_generate` and its test module | N/A | N/A | not applicable (rsynced) |
| `tests/tools/test_generate_procedures_from_spec.py` | Modify | Low: one test module | N/A | N/A | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: two table rows | N/A | N/A | not applicable (rsynced) |

## Design
- Path A: 3 target rows, no public or runtime interface change, no schema change. Only the content of one Traceability bullet changes, and only for blocks that carry a companion section.
- Chosen approach: `companions = extract_companion_files(block.body)` and `", ".join(f"`{p}`" for p in [block.path, *companions])`. This matches `tools/generate_workitem.py:361`. With an empty list the result equals the current `` f"`{block.path}`" ``, which keeps REQ-002 without a branch.
- Alternative not chosen: moving the extractor into a shared `_workitem_*` module. It would change the checker, which the Issue forbids.
- Predictable fallout check (checked in Step 3): module size 7877 B for the generator against the 32768 B gate, so no split row; no covered instruction file gains text, so no skill-size row; no tool is added or removed, so the inventory gains no row and the two existing rows are already target row 3; no test pins a count affected by this change; no generated reference block is touched. Consumer scan: not applicable, no symbol is renamed or removed and no persisted schema or public API changes.
- Validation baseline (checked in Step 5): `radon cc` on the generator reports `_generate` B (9), `parse_spec` B (8), `validate_blocks` B (7), `render_document` A (3); `vulture --min-confidence 80` reports nothing (exit 0); `bandit` reports 0 issues. diff-cover reads `scripts/` only and no `scripts/` file changes, so the diff-cover baseline is `N/A: no scripts/ change`; the 90% threshold of `rules/toolchain.md` section 7 is not measurable for this Plan.

## Implementation steps
1. **Phase 1: Generator change**
   - [ ] In `tools/generate_procedures_from_spec.py`, import `extract_companion_files` and build the `Related target files` value from the target and the body's companions; update the module docstring (`REQ-001`, `REQ-002`, `REQ-004`; `tools/generate_procedures_from_spec.py`)
2. **Phase 2: Tests**
   - [ ] In `tests/tools/test_generate_procedures_from_spec.py`, add the two-companion, one-companion, and no-companion tests and the checker-acceptance test; confirm the companion tests fail against the previous `render_document` (`REQ-002`, `REQ-003`; `tests/tools/test_generate_procedures_from_spec.py`)
3. **Phase 3: Documentation**
   - [ ] Update the generator's rows at lines 205 and 404 of `tools/TOOL_DESCRIPTIONS.md` (`REQ-004`; `tools/TOOL_DESCRIPTIONS.md`)
4. **Phase 4: Verification**
   - [ ] Run the validation plan commands. No deploy step: no `scripts/` or `config/` file changes, and `tools/` is not rsynced to a service (`REQ-003`; `tools/generate_procedures_from_spec.py`, `tests/tools/test_generate_procedures_from_spec.py`, `tools/TOOL_DESCRIPTIONS.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_generate_procedures_from_spec.py` | Unit | `uv run pytest tests/tools/test_generate_procedures_from_spec.py -v` | New and existing tests pass; the companion tests fail when `render_document` is reverted |
| `tools/generate_procedures_from_spec.py` | Static | `uv run ruff format tools/generate_procedures_from_spec.py`, `uv run ruff check tools/generate_procedures_from_spec.py`, `uv run mypy tools/generate_procedures_from_spec.py`, `uv run bandit tools/generate_procedures_from_spec.py` | No findings |
| `tools/generate_procedures_from_spec.py` | Smoke on live data | `uv run python tools/generate_procedures_from_spec.py <spec> --plan <live frozen plan> --dry-run` against a spec that holds a companion section, then `uv run python tools/check_workitem_traceability.py --active-only` | Dry run lists the planned paths; the checker reports no new finding |
| `tools/TOOL_DESCRIPTIONS.md` | Consistency | `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/run_validation_gates.py` (after `git add -N` of any new file) | Exit 0 |

## Risks
- **Risk**: The generator now depends on a public function of the checker, so a rename of `extract_companion_files` breaks the generator → **Mitigation**: the new tests import and exercise it, so such a rename fails the test module at once; likelihood is low.
- **Risk**: A block with a malformed companion section writes a wrong list silently → **Mitigation**: the same extractor feeds the checker's comparison, so the generated value and the check agree by construction; `--plan-coverage` still reports ineligible companions.
- **Risk**: Sibling Issues wfimp004 and wfimp008 edit the same generator and may conflict textually → **Mitigation**: this Plan lands first and touches only `render_document` and the docstring; the later Plans rebase on it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Generator change in `tools/generate_procedures_from_spec.py` | Completed | — | 20261218-095847 |  |
| 2 | Tests in `tests/tools/test_generate_procedures_from_spec.py` | Completed | — | 20261218-095847 |  |
| 3 | Documentation in `tools/TOOL_DESCRIPTIONS.md` | Completed | — | 20261218-095847 |  |
| 4 | Verification of all three files | Completed | — | 20261218-095850 | validation plan run in the code-implementation cycle; smoke used render_document on a live procedure because the CLI --dry-run refuses existing output paths |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-093718_01_tools_generate_procedures_from_spec.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261218-093718_03_tools_TOOL_DESCRIPTIONS.md.md | 3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261217-195112_wfimp001_companion-related-targets.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261218-093203
- **Evidence revision**: fb1815a317d4907bc8f4be7d8b6e7c05b5d49fe1
- **Related target files**: `tools/generate_procedures_from_spec.py`, `tests/tools/test_generate_procedures_from_spec.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue: Required Changes, Implementation Intent; `tools/generate_procedures_from_spec.py:109` | `tools/generate_procedures_from_spec.py` | 1, 4 | AC-1, AC-2, AC-5 | `tests/tools/test_generate_procedures_from_spec.py` | Confirmed by repository evidence |
| REQ-002 | Issue: Constraints, Acceptance Criteria | `tools/generate_procedures_from_spec.py` | 1, 4 | AC-1, AC-2, AC-5 | `tests/tools/test_generate_procedures_from_spec.py` | Explicit in issue |
| REQ-004 | Issue: Documentation Impact; `tools/TOOL_DESCRIPTIONS.md` lines 205 and 404 | `tools/generate_procedures_from_spec.py` | 1, 4 | AC-1, AC-2, AC-5 | `tests/tools/test_generate_procedures_from_spec.py` | Confirmed by repository evidence |
| REQ-003 | Issue: Required Changes, Acceptance Criteria, Testing Expectations | `tests/tools/test_generate_procedures_from_spec.py` | 2, 4 | AC-3, AC-4 | `tests/tools/test_generate_procedures_from_spec.py` | Explicit in issue |
| REQ-004 | Issue: Documentation Impact; `tools/TOOL_DESCRIPTIONS.md` lines 205 and 404 | `tools/TOOL_DESCRIPTIONS.md` | 3, 4 | AC-5 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-093718 -->
