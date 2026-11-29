## Goal
- Replace the substring Create test of `change_kind` with the leading-keyword rule (`REQ-001`) and extend its tests (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tools/fill_affected_areas.py` and its companion test file.

## Assumptions
- The Delete and Modify results are unchanged; the Delete hint is the follow-up flowopt015.
- `re` is already imported (`_CELL_SPLIT`).
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 9 unchanged, 0 changed); the Plan's line citations were re-read in Step 3a and hold.
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan edits only the two rows named in row 5, a compatible overlap (the adrr012 Plan is a Draft).

## Design decisions
- Two compiled patterns and one `is_create(text)` function replace the `CREATE_HINTS` tuple, so the rule has one definition per tool and the tests name it.
- The creation phrases keep a row such as "Add the new module" `Create`.

## Alternatives considered
A word-boundary match, rejected: "new options" contains the whole word `new`, so the Issue's own example would stay `Create` (checked over 61 active rows: 15 substring, 13 word boundary, 2 leading keyword).

## Implementation
### Target file
`tools/fill_affected_areas.py`

### Procedure
Edit `tools/fill_affected_areas.py` lines `:57` and `:83-90`, then the companion test.

### Method
Use Edit; `change_kind` keeps its name, signature, and the Delete and Modify branches.

### Details
1. Replace `CREATE_HINTS = ("create", "new", "generated")` (`:57`) with `CREATE_LEAD_RE = re.compile(r"^[\W_]*(create|new|generate|generated)\b")` and `CREATE_PHRASE_RE = re.compile(r"\bnew (file|module|test|document|doc|tool|script|section|directory|package)\b|\(new\)")`.
2. Add `is_create(text: str) -> bool` (new) returning `bool(CREATE_LEAD_RE.search(text) or CREATE_PHRASE_RE.search(text))` on the lowercased text, with a one-line docstring naming the leading-label convention.
3. In `change_kind` (`:83-90`) replace `any(hint in text for hint in CREATE_HINTS)` with `is_create(text)`; update the docstring sentence only if it names substrings.

### Companion test files
- `tests/tools/test_fill_affected_areas.py`
  - Procedure: extend the `test_change_kind` parametrization with "new options", "Modify: update the row with the new evidence", "Modify (generated): regenerate the manifest", "renewed" (all `Modify`), and "Add the new module", "New: file", "(new) helper" (all `Create`); keep the existing seven cases.
  - Validation: `uv run pytest tests/tools/test_fill_affected_areas.py`.

## Compatibility considerations
N/A: `change_kind` keeps its signature; `CREATE_HINTS` has no importer (`rg`, checked in Step 3a). Rows the tool prints change as listed in the Plan's Background (11 `Create` to `Modify`, 1 `Create` to `Delete`, active Plans).

## Security considerations
N/A: pure text classification.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_fill_affected_areas.py`.
- `uv run ruff format`, `ruff check`, `mypy`, `bandit` on `tools/fill_affected_areas.py`.
- The corpus comparison of the Plan (`change_kind` over the active Plans' rows before and after): changed rows listed and justified.

## Completion criteria
The rule is in place, the existing and new cases pass, and the comparison matches the Plan's Background.

## Out of Scope
- The Delete hint (flowopt015); `tools/TOOL_DESCRIPTIONS.md` (row 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit `CREATE_HINTS` and `change_kind` into the leading-keyword rule | Completed | 20261129-103600 | 20261129-103600 | Changed tools/fill_affected_areas.py (is_create, leading-keyword rule); stale check clean |
| 2 | Extend the `test_change_kind` cases (companion) | Completed | 20261129-103600 | 20261129-103600 | Changed tests/tools/test_fill_affected_areas.py (companion); 29 pass |
| 3 | Run ruff, mypy, bandit, pytest, and the corpus comparison | Completed | 20261129-103600 | 20261129-103600 | ruff, mypy, bandit pass; corpus comparison matches the Plan: 12 rows change (11 Create->Modify, 1 Create->Delete); full suite only the 3 baselined git MCP failures; diff-cover N/A: tools/ not measured |
| 4 | Docs owned by row 5 (`N/A`) | Completed | 20261129-103600 | 20261129-103600 | N/A: row 5 owns the descriptions |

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
- **Requirement ID**: `REQ-001` (Create rule of `change_kind`), `REQ-003` (companion tests)
- **Source issue**: issues/20261127-120102_flowopt004_change-hint-word-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-101701_flowopt004_change-hint-word-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-102240
- **Related target files**: `tools/fill_affected_areas.py`, `tests/tools/test_fill_affected_areas.py`
