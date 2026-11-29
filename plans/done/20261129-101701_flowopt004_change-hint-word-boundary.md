## Goal
- Stop `tools/fill_affected_areas.py` and `tools/audit_plan_target_paths.py` from reading a substring such as `new` inside ordinary text as a create signal, by matching the leading keyword of `Change Responsibility` instead of a word anywhere in it.

## Priority
Medium

## Scope
- **In-Scope**: the Create rule of `change_kind` and of the audit's create hint, tests for both, the before and after comparison over all Plans, and the two tool rows of `tools/TOOL_DESCRIPTIONS.md` that name the rule.
- **Out-of-Scope**: the Delete hint (a follow-up Issue, flowopt015); changing which hints exist (`create`, `new`, `generated`, `manifest;`, `registry;`); a shared helper module.
- **Dependencies**: N/A: none. The follow-up Issue flowopt015 (Delete hint) waits for this Plan, not the reverse.

## Background
- The tools test `hint in text` (`tools/fill_affected_areas.py:57,83-90`, `tools/audit_plan_target_paths.py:16,43,50`).
- Adversarial verification (Step 2): a word-boundary match, as the Issue proposes, does not fix its own example. "new options" contains the whole word `new`, so `\bnew\b` still returns `Create`. Over the 61 target rows of the active Plans, substring matching gives 15 `Create` rows and a word boundary gives 13; a rule on the leading word gives 2, and the 13 others are all existing files whose text starts with `Modify` (checked in Step 2 against the filesystem).
- The convention is a leading label: `Modify` starts 3348 of the 8216 target rows of all Plans, `Create` 255, `New` 179; 230 rows of existing files contain the whole word `create` and 470 the whole word `new` (checked in Step 2).
- Audit corpus comparison (the Issue's second Required Change), with the candidate rule applied to every Plan in `plans/` and `plans/done/`: the 8 active Plans give 0 findings before and after; the 3186 archived Plans give 1280 before and 1319 after, with no finding removed and 39 added, each a path that no longer exists (renamed or removed documents and tests) which a word such as `new` in the text had hidden (checked in Step 2). The default run audits only `plans/*.md`, so the gate result is unchanged.
- `fill_affected_areas.py` comparison over the active Plans: 12 rows change, 11 from `Create` to `Modify` (existing files, correct) and 1 from `Create` to `Delete` (`tests/eventbus/test_eventbus_publish.py`, "Modify: remove the JSONL-content assertions": still wrong, caused by the Delete hint, tracked as flowopt015).
- The Issue's `不明` (does an archived Plan rely on a substring spelling such as `renewed`) is answered: no active Plan does; archived Plans differ only as listed above.

## Problem
Substring or word matching classifies existing files as new whenever the text mentions "new evidence", "new options", or "a generated block", so `Affected areas` gets a wrong `Change`, churn, and bus factor, and the audit skips the existence check of a missing path.

## Reason for Change
The wrong value is written by hand-corrected rows in every Plan that says "new" in an existing-file row.

## Implementation Intent
Treat `Change Responsibility` as `Label: text`: the cell is a create signal when it starts (after any non-letters) with `create`, `new`, `generate`, or `generated`, or when it names a creation outright (`new file`, `new module`, `new test`, `new document`, `new tool`, `new script`, `new section`, `new directory`, `new package`, or `(new)`). The audit keeps `manifest;` and `registry;` as exact tokens.

## Requirements
- `REQ-001`: `change_kind` returns `Create` only under the rule above; the Delete and Modify results are otherwise unchanged.
- `REQ-002`: the audit's create signal follows the same rule plus the two exact tokens.
- `REQ-003`: both test files cover the rule: "new options", "Modify: update the row with the new evidence", "Modify (generated): regenerate the manifest", and "renewed" are not create signals; "New file", "Create the tool", "generated block", "Add the new module" are; and a parity test shows the two tools agree on a shared sample.
- `REQ-004`: the before and after comparison is recorded (done in Step 2, repeated by the implementation phase on the final code).
- `REQ-005`: the two tool rows in `tools/TOOL_DESCRIPTIONS.md` describe the leading-keyword rule.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/fill_affected_areas.py` | Modify: replace the `CREATE_HINTS` substring test in `change_kind` with the leading-keyword rule | A substring such as `new` classifies existing files as `Create` | `REQ-001`; AC-1 | `CREATE_HINTS` at `:57`, `change_kind` at `:83-90`; 9874 B against the 24576 B gate (checked in Step 3) | `tests/tools/test_fill_affected_areas.py` | Verified |
| `tests/tools/test_fill_affected_areas.py` | Modify: extend the `test_change_kind` cases | The cases at `:100-107` pin only whole-cell inputs (checked in Step 3) | `REQ-003`; AC-3 | `test_change_kind` parametrization (checked in Step 3) | `N/A: this row is the test file` | Verified |
| `tools/audit_plan_target_paths.py` | Modify: replace the `any(h in rest ...)` tests with the same rule and the two exact tokens | The same substring flaw hides a missing path | `REQ-002`; AC-2 | `CREATE_HINTS` at `:16`, uses at `:43` and `:50`; `audit` complexity C (19) (checked in Step 3) | `tests/tools/test_audit_plan_target_paths.py` | Verified |
| `tests/tools/test_audit_plan_target_paths.py` | Modify: add the rule cases and the parity test | No test covers a create hint (checked in Step 3) | `REQ-003`; AC-3 | `_row`, `_plan`, `_touch` helpers (checked in Step 3) | `N/A: this row is the test file` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: the two rows that name the hint rule | The rows say `create`/`new`/`generated` without a position (checked in Step 3) | `REQ-005`; AC-5 | Rows beginning `fill_affected_areas.py` and `audit_plan_target_paths.py` in the Reads table (checked in Step 3) | `N/A: documentation row, checked by check_tool_descriptions_sync.py` | Verified |

Rules: one row per file, paths in backticks, rows in implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `skills/issue-to-plan/workflow.md` | Step 8b: a row for a not-yet-existing file must state create or new | `REQ-002` |
| `templates/plan.md` | The `Change Responsibility` column and the `Affected areas` change values | `REQ-001` |

## Acceptance Criteria
- AC-1 (`REQ-001`): "new options" and "Modify: update the row with the new evidence" are `Modify`; "New file", "Create the tool", and "generated block" stay `Create`; "create and remove" stays `Create`.
- AC-2 (`REQ-002`): the audit reports a missing path whose text says "new options" and accepts one whose text starts with `Create`, `New`, or `generated`, or contains `manifest;` or `registry;`.
- AC-3 (`REQ-003`): the cases of `REQ-003` pass, including the parity test.
- AC-4 (`REQ-004`): the audit over `plans/*.md` still reports 0 findings; over `plans/done/*.md` the findings are the 1280 before plus only paths that no longer exist, listed in the report.
- AC-5 (`REQ-005`): both rows describe the rule; `tools/check_tool_descriptions_sync.py` passes.

## Tests
- `REQ-001`, `REQ-003`: `tests/tools/test_fill_affected_areas.py` and `tests/tools/test_audit_plan_target_paths.py` (existing tests of both tools must still pass).
- `REQ-004`: the comparison script run in the implementation phase.

## Documentation Impact
Yes. The two tool rows (`REQ-005`); `docs/*.md` is not affected.

## Assumptions
- Design decision: the rule is duplicated in the two tools as a small regex each, with a parity test, because a shared module would need the `_tool_common` import bootstrap in both tools and a new inventory entry for a few lines. Alternative considered: one shared helper; rejected for that cost.
- Design decision: the creation phrases (`new file`, `(new)`, and the others) are kept so a row such as "Add the new module" stays `Create`; without them 9 archived rows for since-removed files and an unknown number of active rows would lose the signal.
- A cell that starts with `Modify` and says "create" later (for example "Modify: create the helper") becomes `Modify`; the filesystem check of the audit still requires the file to exist, so a real creation phrased that way needs `Create` or a creation phrase, as `skills/issue-to-plan/workflow.md` Step 8b already states.
- Overlap (Step 8b): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the Plans adrr009, adrr011, and adrr012; this Plan edits only the two rows named here, a compatible overlap.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether "Remove X and add Y" rows should be `Delete` or `Modify` | Owner decision on the Delete rule | The follow-up Issue flowopt015 (Delete hint); this Plan does not touch it | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/fill_affected_areas.py` | Modify | Low: used by `issue-to-plan` Path B Step 5 only | 1 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_fill_affected_areas.py` | Modify | Low: its own suite | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/audit_plan_target_paths.py` | Modify | Medium: the freeze gate of every Plan (`issue-to-plan` Step 8b) | 2 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_audit_plan_target_paths.py` | Modify | Low: its own suite | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: inventory text | 88 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path B (5 target rows). Architecture: both tools use the standard library only and have no importer except their tests and the workflow text; no layering contract applies. Dependency graph: callers are `issue-to-plan` Steps 5 and 8b. Historical: 1 to 2 commits in 30 days per file. Operational: none.
- Rule (both tools): `_LEAD = ^[\W_]*(create|new|generate|generated)\b` on the lowercased cell, `_PHRASE = \bnew (file|module|test|document|doc|tool|script|section|directory|package)\b|\(new\)`; the audit adds `manifest;` and `registry;` as substring tokens, unchanged.
- Consumer scan (Step 3): no symbol is renamed or removed; `change_kind` keeps its signature: not affected.
- Predictable fallout check (Step 3): module size not affected (9874 B and 2624 B against the 24576 B gate); skill size not affected (no covered instruction file changes); pinned counts: `rg` finds no test pinning the hint tuples' length; tool inventory: two rows edited, none added; generated blocks not affected.
- Validation baseline (Step 5): `radon cc` `change_kind` A (5), `audit` C (19); bandit and vulture have no finding on these files in the baseline run; diff-cover is `N/A: tools/ is not measured by --cov=scripts`.

## Implementation steps
1. **Phase 1: fill_affected_areas (`REQ-001`, `REQ-003`)**
   - [ ] Replace the Create rule in `tools/fill_affected_areas.py` (`REQ-001`).
   - [ ] Extend `test_change_kind` in `tests/tools/test_fill_affected_areas.py` (`REQ-003`).
2. **Phase 2: audit_plan_target_paths (`REQ-002`, `REQ-003`)**
   - [ ] Replace the two hint tests in `tools/audit_plan_target_paths.py` (`REQ-002`).
   - [ ] Add the rule cases and the parity test to `tests/tools/test_audit_plan_target_paths.py` (`REQ-003`).
3. **Phase 3: tool rows (`REQ-005`)**
   - [ ] Update the two rows in `tools/TOOL_DESCRIPTIONS.md` (`REQ-005`).
4. **Phase 4: Validation (`REQ-004`, `REQ-005`)**
   - [ ] Re-run the before and after audit comparison on the final code, the `tools/` validation sequence of `routing.md` "Adding a new tool", and `tools/check_tool_descriptions_sync.py`; no deploy step, since no `scripts/` or `config/` file changes (`REQ-004`, `REQ-005`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/fill_affected_areas.py`, `tools/audit_plan_target_paths.py` | Unit | `uv run pytest tests/tools/test_fill_affected_areas.py tests/tools/test_audit_plan_target_paths.py`; `ruff`, `mypy`, `bandit` on both files | all pass |
| `tools/audit_plan_target_paths.py` | Corpus comparison | the audit over every Plan in `plans/` and `plans/done/` before and after; `uv run python tools/audit_plan_target_paths.py` | active: 0 findings; archived: before-set contained in after-set, additions listed |
| `tools/fill_affected_areas.py` | Corpus comparison | `change_kind` over the active Plans' rows before and after | changed rows listed and justified |
| `tools/TOOL_DESCRIPTIONS.md` | Inventory sync | `uv run python tools/check_tool_descriptions_sync.py` | exit 0 |

## Risks
- **Risk**: a real creation phrased in the middle of a `Modify` cell loses its signal → **Mitigation**: the creation phrases cover the common wording, the audit still reports a missing path, and Step 8b of `issue-to-plan` already requires `create` or `new` in the cell.
- **Risk**: the duplicated rule drifts between the two tools → **Mitigation**: the parity test compares them on a shared sample.
- **Risk**: the stricter audit adds findings on archived Plans → **Mitigation**: the default run audits only `plans/*.md` (0 findings); the 39 additions are listed and are existence findings, not regressions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | fill_affected_areas | Completed | — | 20261129-103333 |  |
| 2 | audit_plan_target_paths | Completed | — | 20261129-103333 |  |
| 3 | Tool rows | Completed | — | 20261129-103333 |  |
| 4 | Validation | Completed | — | 20261129-103700 | corpus comparison re-run on the final code matches the Plan; ruff, mypy, bandit, sync checker pass; full suite only the 3 baselined git MCP failures |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261129-102240_01_tools_fill_affected_areas.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261129-102240_03_tools_audit_plan_target_paths.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261129-102240_05_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261127-120102_flowopt004_change-hint-word-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261129-101701
- **Evidence revision**: b7820235b94c22abf4a1c5936243e5df87d948ed
- **Related target files**: `tools/fill_affected_areas.py`, `tests/tools/test_fill_affected_areas.py`, `tools/audit_plan_target_paths.py`, `tests/tools/test_audit_plan_target_paths.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 1; Background (the wfeff008 example) | `tools/fill_affected_areas.py` | 1 | AC-1 | pytest; corpus comparison | Confirmed by repository evidence |
| REQ-003 | Required Changes 3 | `tests/tools/test_fill_affected_areas.py` | 1 | AC-1, AC-3 | pytest | Explicit in issue |
| REQ-002 | Required Changes 1; Implementation Intent | `tools/audit_plan_target_paths.py` | 2 | AC-2 | pytest; corpus comparison | Confirmed by repository evidence |
| REQ-003 | Required Changes 3 | `tests/tools/test_audit_plan_target_paths.py` | 2 | AC-2, AC-3 | pytest | Explicit in issue |
| REQ-004 | Required Changes 2; Acceptance Criteria 2 | `tools/audit_plan_target_paths.py` | 4 | AC-4 | corpus comparison | Confirmed by repository evidence |
| REQ-005 | Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-5 | `check_tool_descriptions_sync.py` | Explicit in issue |