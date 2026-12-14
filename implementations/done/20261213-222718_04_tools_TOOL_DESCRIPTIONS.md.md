## Goal

- Register the new `tools/_compat_pattern_prefilter.py` helper in `tools/TOOL_DESCRIPTIONS.md` so `tools/check_tool_descriptions_sync.py` keeps exiting 0, and refresh the `check_compat_shims.py` row so its wording names the new `--jobs` option and the prefilter (`REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `Index` table row for the new helper (the `Shared base` category the private helpers already use), the `check_compat_shims.py` `Index` row at `tools/TOOL_DESCRIPTIONS.md:133`, and the checker/helper rows in the scope table at `tools/TOOL_DESCRIPTIONS.md:291-292` if their wording must follow the new option.
- Out of scope: every other row of that document, the helper implementation (procedure `20261213-222718_01`), and the checker implementation (procedure `20261213-222718_03`).

## Assumptions

- `tools/check_tool_descriptions_sync.py:131-140` errors for any `tools/` file not mentioned anywhere in the document, and `_`-prefixed files are included in that live-file set (46 such rows exist in the `Index` table at `06fdd8112`), so the new helper must gain a mention in the same commit series that adds it.
- `tools/check_tool_descriptions_sync.py:91-115` exempts private modules from the first-word verb rule (`public = {name for name in names if not name.startswith("_")}`), so `_compat_pattern_prefilter.py` needs no `ALLOWED_VERBS` or `WEAK_VERB_TOOLS` entry.
- The `Index` table (`tools/TOOL_DESCRIPTIONS.md:78-249`) is the row set the Plan's evidence names, and `Shared base` is the category the 43 private helper rows already use there.
- The checker's row is at `:133` at `06fdd8112` (it was at `:115` when the Plan was written; upstream work added rows above it), and line numbers shift as rows are added, so the edit must locate rows by file name, never by line number.

## Design decisions

- One `Index` row for the helper, category `Shared base`, in the table's existing alphabetical neighborhood rather than appended at the end: the table is read as an index, and the private-helper rows already cluster by that category.
- Wording discipline for the new row: name what the module owns (`derive_anchors`, `live_patterns`, `AST_RULE_ANCHORS`, `needs_ast_parse`, `run_files`), state that it cannot run standalone, and state the conservative-skip contract ("no usable literal means never skipped"), because that is the claim a later reader needs to trust the gate.
- The `check_compat_shims.py` row is refreshed in place, not replaced: keep every existing claim about what is checked (the compat patterns, the AST rules, the contract guards, the no-compatibility policy) and add only the two new facts — `--jobs` parallelism and the prefilter — because `REQ-004` forbids changing what the tool checks and this row is its documentation.
- `tools/TOOL_DESCRIPTIONS.md` is documentation of a tool's current behavior, so the row must describe the state after the Plan lands; write it in the same commit as procedure `20261213-222718_03`'s change, not before it.

## Alternatives considered

- Documenting the helper only in the `Shared base` prose paragraphs (the style `_atomic_write.py` uses at `tools/TOOL_DESCRIPTIONS.md:55-58`) and skipping an `Index` row: rejected — an `Index` row is what makes the row set consistent with the live file set the way the existing 43 `Shared base` rows are, and the Plan's row 4 wording ("Shared base row") names a row.
- Adding the helper to the path-scoped checker table (`:291-292`) but not to the `Index`: rejected as the primary shape, because the `Index` is the canonical row set for the sync check; a scope-table row is a follow-on refresh of the neighbouring rows, kept only where their sentences would otherwise become stale (the `check_compat_shims.py` scope row at `:291` describes how the checker runs).
- Marking the new helper as a `Consistency checker (private)` like `_compat_leftover_phrases.py` at `:134`: rejected — the helper performs no check by itself; the checker calls it, which is exactly the `Shared base` distinction.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md` (modify)

### Procedure
1. Confirm the live state before editing: `uv run python tools/check_tool_descriptions_sync.py` exits 0 today, and `rg -n "^\| \`check_compat_shims.py\`" tools/TOOL_DESCRIPTIONS.md` gives the current row positions of the checker's `Index` row and its scope-table row.
2. Add one `Index` table row for `_compat_pattern_prefilter.py`: category `Shared base`, purpose naming the anchor derivation, the per-file live-pattern lookup, the AST anchor set and the ordered process-pool runner, and the "cannot run standalone" fact.
3. Refresh the `check_compat_shims.py` `Index` row (`:133` at `06fdd8112`) so it names `--jobs` (default `os.cpu_count() or 1`) and states that the compat pattern loop runs over a prefiltered pattern list supplied by `_compat_pattern_prefilter.py`, leaving the rest of the sentence intact.
4. Refresh the checker's scope-table row (`:291`) only where its wording describes how the tool runs, so it stays true after the change; leave `_compat_leftover_phrases.py`'s rows (`:134`, `:292`) untouched unless a sentence becomes false.
5. Re-run `uv run python tools/check_tool_descriptions_sync.py` and record `No issues found`, exit 0.

### Method
- Locate rows by name with `rg -n "^\| \`check_compat_shims.py\`" tools/TOOL_DESCRIPTIONS.md` and edit with exact-context replacements; never address a row by the line number recorded in the Plan (`115` is stale, `133` is current, and step 2 shifts the numbers below it).
- Match the table cell style already used by neighbouring `Shared base` rows: single-line cells, backticked identifiers, no embedded pipe characters in the purpose text (an unescaped `|` breaks the row).
- Keep every factual claim in the added text verifiable against the code it describes: the option name and default come from procedure `20261213-222718_03`, and the function names come from procedure `20261213-222718_01`. Write the row only after those two procedures have landed, so the claims are true at the commit that adds them.
- Follow `rules/skill-runtime.md` "Current behavior" phrasing: present tense, no forward-looking promise language, and no `Needs confirmation` marker in a tool row.

### Details
- The `Index` table's cell order is `| File | Category | Purpose |`; the helper row must use that exact shape (three cells, backticked file name).
- The new row adds roughly 300-400 B to a document with no size gate (`tools/check_skill_size.py:53-60` covers `rules/*.md`, not `tools/`), so no size accounting is needed here.
- Do not add a CLI-usage block for the helper: it cannot run standalone, and the document's `Invocation forms` section lists runnable forms only.
- Do not restate the Plan's timing numbers in the row: measured wall times belong in `docs/00_governance/governance_04_documentation-checks.md` section 4 (procedure `20261213-222718_06`), not in a tool index row.

## Compatibility considerations

- `tests/tools/test_check_tool_descriptions_sync.py` pins the sync tool's behavior (documented-name set versus live-file set), not any specific row text, so an added row and a refreshed cell satisfy it without touching tests.
- The row addition must land in the same commit series as the helper's creation: a commit that adds `tools/_compat_pattern_prefilter.py` without this row fails `tools/check_tool_descriptions_sync.py`, which `Phase 7` of the Plan runs.
- The refreshed checker row must not claim a scan-set or flag change: `REQ-004` keeps the scan set and flags as they are, and `tests/tools/test_no_compatibility_policy_gate.py:225-245` pins the invocation that the row describes.
- No `deploy/deploy.sh` change: this document is rsynced with `tools/`.

## Security considerations

- N/A: documentation-only change. The one integrity risk is a row that describes an option or function the code does not have, which the "write the row after the code lands" ordering in `Method` prevents.

## Rollback considerations

- Delete the added `Index` row and restore the checker's original wording in the same revert as the code revert (procedures `20261213-222718_01` and `20261213-222718_03`); leaving the row while the file is gone fails `tools/check_tool_descriptions_sync.py` with "mentioned in TOOL_DESCRIPTIONS.md but does not exist in tools/".

## Validation plan

- `uv run python tools/check_tool_descriptions_sync.py` — `No issues found`, exit 0, with `_compat_pattern_prefilter.py` named (`AC-5`).
- `uv run pytest tests/tools/test_check_tool_descriptions_sync.py -q` — exit 0 (`REQ-008`).
- `uv run python tools/run_validation_gates.py` — exit 0 (`AC-5`).
- Manual read-back: the refreshed `check_compat_shims.py` row still names the compat patterns, the AST rules, the contract guards and the no-compatibility policy, and now also names `--jobs` and the prefilter (`REQ-006`).

## Completion criteria

- `tools/check_tool_descriptions_sync.py` exits 0 with the new helper documented and no stale row (`AC-5`).
- The `check_compat_shims.py` row names `--jobs` and the prefilter and no longer describes the pattern loop as unfiltered.
- No row outside the checker's rows and the new helper's row changed.

## Out of Scope

- `tools/_compat_pattern_prefilter.py`, `tools/check_compat_shims.py`, `tools/_compat_leftover_phrases.py` (procedures `20261213-222718_01` to `20261213-222718_03`), `tests/tools/test_check_compat_shims.py` (procedure `20261213-222718_05`), `docs/00_governance/governance_04_documentation-checks.md` (procedure `20261213-222718_06`), and `rules/tool-gates.md` (procedure `20261213-222718_07`).
- Every other row of `tools/TOOL_DESCRIPTIONS.md`, the `Tool lifecycle` section (`:61-77`), and the unreferenced-tool inventory commands, which `rules/workflow-lifecycle.md` governs separately.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm current row positions and a clean sync run | Completed | 20261214-090500 | 20261214-090500 | Verified by name, not by line number - the checker row was at line 133 before the edit and its scope-table row at 291, so both were found by exact context and the Plan's line 115 was not used. The sync check reports the live-file set against the documented set and includes underscore-prefixed files, so the new helper needed a mention. Counts confirmed - 46 private Index rows at generation time, 47 with the added row, and 43 Shared base rows before it and 44 after. Correction - the procedure states the sync check exits 0 today, which was true at generation time before the helper landed; at execution it exited 1 for the undocumented helper until step 2 added the row. Private modules are exempt from the first-word verb rule, so no ALLOWED_VERBS or WEAK_VERB_TOOLS entry is needed. |
| 2 | Add the `Shared base` Index row for `_compat_pattern_prefilter.py` | Completed | 20261214-090600 | 20261214-090600 | Delivered as the procedure states - one Index row, category Shared base, placed at its alphabetical position in the existing Shared base block between _baseline_notes.py and _docs_consistency_lib.py rather than appended at the end, three cells, single line, no embedded pipe. Purpose names derive_anchors, live_patterns, AST_RULE_ANCHORS, needs_ast_parse and run_files, the never-skipped contract, and cannot run standalone. Every claim reads back against the helper source, and no Invocation forms block was added because the module has no runnable form. |
| 3 | Refresh the `check_compat_shims.py` row to name `--jobs` and the prefilter | Completed | 20261214-090700 | 20261214-090700 | Refreshed in place, both facts appended at the end of the existing purpose cell with the earlier claims untouched. The added facts name --jobs with default os.cpu_count() or 1 and the prefiltered pattern list supplied by _compat_pattern_prefilter.py, matching the code that landed in row 3. |
| 4 | Run the sync checker, the sync tests and `run_validation_gates.py` | Completed | 20261214-090800 | 20261214-090800 | Scope-table row refreshed only where it describes how the tool runs - the AST-rule sentence now states that a file is parsed only when its content contains one of the names the rules can react to, and one clause records that per-file work runs in sorted order through --jobs workers with a worker failure reported on stderr and exit 1. The _compat_leftover_phrases.py rows were left untouched because no sentence in them became false. Read-back confirms the checker row still names the compat patterns, the AST rules, the contract guards and the no-compatibility policy. check_tool_descriptions_sync.py reports No issues found and names the helper, exit 0; its 9 tests pass; run_validation_gates.py exits 0 over the 10 changed files. No row outside the checker rows and the new helper row changed. |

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
- **Requirement ID**: `REQ-006` (the new helper is registered in the tool inventory), `REQ-008` (the existing suites stay green)
- **Source issue**: `issues/20261212-215343_compatshim001_check-compat-shims-costs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-162301_compatshim001_check-compat-shims-costs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-222718
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
