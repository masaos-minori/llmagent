## Goal
- Replace the two substring create tests of `audit` with the same leading-keyword rule plus the two exact tokens (`REQ-002`) and cover it (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tools/audit_plan_target_paths.py` and its companion test file.

## Assumptions
- Row 1 is implemented first; the rule text is the same in both tools.
- `rest` is the lowercased second cell (`:38`), so the rule runs on it directly; leading whitespace is skipped by the `[\W_]*` prefix.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 9 unchanged, 0 changed); the Plan's line citations were re-read in Step 3a and hold.
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan edits only the two rows named in row 5, a compatible overlap (the adrr012 Plan is a Draft).

## Design decisions
- Keep `manifest;` and `registry;` as exact substring tokens (Issue constraint) in a `CREATE_TOKENS` (new) tuple.
- Add a parity test so the two copies of the rule cannot drift.

## Alternatives considered
Import the rule from `tools/fill_affected_areas.py`, rejected: the tools would need the `_tool_common` import bootstrap, and `audit_plan_target_paths.py` is also run as a script from `tools/`.

## Implementation
### Target file
`tools/audit_plan_target_paths.py`

### Procedure
Edit `tools/audit_plan_target_paths.py` at `:16`, `:43`, `:50`, then the companion test.

### Method
Use Edit; `audit`'s signature, messages, and exit codes stay.

### Details
1. Replace `CREATE_HINTS = (...)` (`:16`) with `CREATE_TOKENS = ("manifest;", "registry;")` and `CREATE_LEAD_RE = re.compile(r"^[\W_]*(create|new|generate|generated)\b")` and `CREATE_PHRASE_RE = re.compile(r"\bnew (file|module|test|document|doc|tool|script|section|directory|package)\b|\(new\)")`.
2. Add `_is_create(rest: str) -> bool` (new): `bool(CREATE_LEAD_RE.search(rest) or CREATE_PHRASE_RE.search(rest) or any(t in rest for t in CREATE_TOKENS))`.
3. At `:43` and `:50` replace `any(h in rest for h in CREATE_HINTS)` with `_is_create(rest)`.
4. Do not change the `registry/` branch structure; `audit` keeps complexity C (19) or lower.

### Companion test files
- `tests/tools/test_audit_plan_target_paths.py`
  - Procedure: keep `test_create_hint_in_second_cell_exempts_missing_target` (its inputs `{hint} file` all start with a hint); add: a missing path whose cell says "Update the row with the new options" is reported, one that starts with "Create", "New", or "generated" or contains "Add the new module" is exempt; and a parity test (import `tools.fill_affected_areas` as `fa`) asserting `fa.change_kind(text) == "Create"` iff the audit exempts a missing path for the same text, over a shared sample of at least eight texts.
  - Validation: `uv run pytest tests/tools/test_audit_plan_target_paths.py`.

## Compatibility considerations
N/A: messages and exit codes are unchanged; archived Plans gain 39 existence findings in the optional all-Plans run (listed in the Plan), and the default `plans/*.md` run stays at 0 findings.

## Security considerations
N/A: read-only audit of repository files.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_audit_plan_target_paths.py`.
- `uv run ruff format`, `ruff check`, `mypy`, `bandit` on `tools/audit_plan_target_paths.py`.
- `uv run python tools/audit_plan_target_paths.py` reports 0 findings; the before and after comparison over `plans/*.md` and `plans/done/*.md`: before-set contained in after-set, the additions listed (expected 39, all paths that no longer exist).

## Completion criteria
The rule and tokens are in place, the existing parametrized hint test still passes, the new cases and the parity test pass, and the comparison matches the Plan.

## Out of Scope
- The Delete hint; changing which hints exist.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace `CREATE_HINTS` with the rule and tokens, and the two `any(...)` calls | Completed | 20261129-103600 | 20261129-103600 | Changed tools/audit_plan_target_paths.py (CREATE_TOKENS, _is_create); stale check clean |
| 2 | Add the rule cases and the parity test (companion) | Completed | 20261129-103600 | 20261129-103600 | Changed tests/tools/test_audit_plan_target_paths.py (companion); rule cases and parity test, 63 pass with the fill tests |
| 3 | Run ruff, mypy, bandit, pytest, and the corpus comparison | Completed | 20261129-103600 | 20261129-103600 | ruff, mypy, bandit pass; audit over all Plans: active 0 -> 0, archived 1280 -> 1319 (before-set contained, 39 added, all missing paths); audit complexity C(19) -> C(17) |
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
- **Requirement ID**: `REQ-002` (audit create signal), `REQ-003` (companion tests)
- **Source issue**: issues/20261127-120102_flowopt004_change-hint-word-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-101701_flowopt004_change-hint-word-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-102240
- **Related target files**: `tools/audit_plan_target_paths.py`, `tests/tools/test_audit_plan_target_paths.py`
