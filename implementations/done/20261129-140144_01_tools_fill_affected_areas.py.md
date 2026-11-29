## Goal
- Replace the `DELETE_HINTS` substring test of `change_kind` with `is_delete` (new): `Delete` only when the cell states a file deletion (`REQ-001`), with tests (`REQ-002`) and the recorded comparison (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tools/fill_affected_areas.py` and its companion test file.

## Assumptions
- Rule measured in Step 2 over all Plans: the substring rule flags 619 rows (483 existing files), the rule below 53 (43 missing paths); the 7 `Delete` rows of the active Plans are all wrong today.
- `re` is imported; `is_create` already exists from flowopt004.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 5 unchanged, 0 changed); the cited lines were re-read in Step 3a and hold.
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan only adds two rows, a compatible overlap.

## Design decisions
- Two patterns and one function beside `is_create`; `change_kind` keeps Create first, then Delete, then Modify.

## Alternatives considered
Leading keyword only, rejected: of 332 rows that start with `delete` or `remove`, 235 name files that still exist.

## Implementation
### Target file
`tools/fill_affected_areas.py`

### Procedure
Edit `tools/fill_affected_areas.py` at `:62` and `:96-103`, then the companion test.

### Method
Use Edit; `change_kind` keeps its name and signature.

### Details
1. Replace `DELETE_HINTS = ("delete", "remove")` (`:62`) with two compiled patterns:
   `DELETE_LEAD_RE = re.compile(r"^[\W_]*(delete|remove)\b(\W+\w+){0,5}?\W+(file|module|script|tool|shim|document|doc|test file)\b")` and
   `DELETE_LABEL_RE = re.compile(r"^[\W_]*delete\b\s*([:(—-]|$)")`.
2. Add `is_delete(text: str) -> bool` (new) beside `is_create`: `bool(DELETE_LEAD_RE.search(text) or DELETE_LABEL_RE.search(text))` on the lowercased text, with a one-line docstring: a deletion is stated by a file noun after the leading verb or by the `Delete` label, so removing wrapper methods is a modification.
3. In `change_kind` replace `if any(hint in text for hint in DELETE_HINTS):` with `if is_delete(text):`.

### Companion test files
- `tests/tools/test_fill_affected_areas.py`
  - Procedure: extend the `test_change_kind` parametrization with `Modify` for the texts: Modify: remove the assertions; Delete the line `x` (line `:127`); Remove wrapper methods; delete the post-commit block; Remove X and add Y; and `Delete` for the texts: Delete the file; Delete: obsolete; Delete. The existing cases (Delete the module, remove the shim, create and remove) keep passing.
  - Validation: `uv run pytest tests/tools/test_fill_affected_areas.py`.

## Compatibility considerations
N/A: `change_kind` keeps its signature; `DELETE_HINTS` has no importer (`rg`, checked in Step 3a). Rows the tool prints change as listed in the Plan: the 7 active `Delete` rows become `Modify`.

## Security considerations
N/A: pure text classification.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_fill_affected_areas.py`.
- `uv run ruff format`, `ruff check`, `mypy`, `bandit` on both files.
- Corpus comparison: `change_kind` before and after over the rows of all Plans (`plans/` and `plans/done/`): flagged `Delete` rows 619 to 53; the active Plans 7 to 0; list the classes.

## Completion criteria
The rule is in place, all cases pass, and the comparison matches the Plan.

## Out of Scope
- The Create rule; `tools/audit_plan_target_paths.py`; `tools/TOOL_DESCRIPTIONS.md` (row 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `is_delete` (new) and use it in `change_kind` | Completed | 20261129-143500 | 20261129-143500 | Added is_delete to tools/fill_affected_areas.py (DELETE_LEAD_RE, DELETE_LABEL_RE); stale check clean |
| 2 | Extend the `test_change_kind` cases (companion) | Completed | 20261129-143500 | 20261129-143500 | Extended test_change_kind (companion); 37 pass |
| 3 | Run ruff, mypy, bandit, pytest, and the corpus comparison | Completed | 20261129-143500 | 20261129-143500 | ruff, mypy, bandit pass; corpus comparison over 8244 rows: Delete 612 to 53 (43 missing paths kept, 10 existing flagged); active Plans 6 to 0; 92 missing-path rows and 467 existing-file rows moved to Modify; full suite 16598 passed; the 3 failures and 25 errors of tests/eventbus/test_eventbus_auth.py (missing table retention_participants) are the same as on origin/master e0acbdd3e and unrelated |
| 4 | Docs owned by row 3 (`N/A`) | Completed | 20261129-143500 | 20261129-143500 | N/A: row 3 owns the docs |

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
- **Requirement ID**: `REQ-001` (the Delete rule), `REQ-002` (companion tests), `REQ-003` (corpus comparison)
- **Source issue**: issues/20261129-101701_flowopt015_apply-the-leading-keyword-rule-to-the-delete-hint.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-131627_flowopt015_apply-the-leading-keyword-rule-to-the-delete-hint.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-140144
- **Related target files**: `tools/fill_affected_areas.py`, `tests/tools/test_fill_affected_areas.py`
