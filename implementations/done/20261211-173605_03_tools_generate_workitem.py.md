## Goal
Make the generator produce canonical Issue filename slugs by delegating `slugify_title` to the shared rule module and refusing an empty slug (REQ-001 caps the slug at four words, REQ-002 refuses an empty slug, REQ-005 keeps this file under the size gate).

## Scope
**Release unit**: generation-slug

`tools/generate_workitem.py` only.

## Assumptions
- `tools/_workitem_slug_rules.py` exists with `normalize_issue_slug` and its four-word cap; procedure 02 has a lower sequence number.
- `slugify_title` has exactly one call site, `issue_output_path` (line 183), and `--kind issue` reaches it through line 433.
- Size measured in Plan Step 3: 28059 bytes against `DEFAULT_LIMIT = 32768` (`tools/check_module_size.py` line 43), headroom 4709 bytes, no row in `tools/check_module_size_tools_baseline.txt`.
- The fixtures of procedure 01 already express the expected filenames and the refusal.

## Design decisions
- Delegate rather than reimplement: the normalization body lives in the shared module, and this file only adapts the empty result into `GenerationError`, which is what REQ-005 forbids inlining here.
- Keep the plan-name path untouched: `slug_from_issue_filename`, `_ISSUE_STEM_RE` (line 106), `_ISSUE_ID_RE` (line 107), and `_PLAN_SLUG_RE` (line 108) stay as they are, so the existing refusal fixtures (procedure 01 cites them at lines 349-353) keep their meaning.

## Alternatives considered
- Refuse any title whose slug exceeds four words, matching `tools/generate_issue_batch.py` — rejected in the Plan: `--title` is free-form prose at the command line, so truncation keeps the common case usable and the full title stays in the H1.

## Implementation
### Target file
`tools/generate_workitem.py`

### Procedure
1. Add one import to the existing `tools._*` import block (lines 85-86): `from tools._workitem_slug_rules import normalize_issue_slug` (new), positioned so ruff's `I` rules stay satisfied.
2. Rewrite `slugify_title` (lines 171-173) to call `normalize_issue_slug(title)`, raise `GenerationError` when the result is empty, and otherwise return it; keep the `def slugify_title(title: str) -> str:` signature.
3. Write the error message so it names the rule and points at `skills/issue-creator/SKILL.md`'s English-slug instruction (REQ-002), for example: `title {title!r} normalizes to an empty slug: write the title in ASCII so the filename slug matches [a-z0-9]+(?:[_-][a-z0-9]+){0,3} (see skills/issue-creator/SKILL.md)`.
4. Leave `issue_output_path` (line 183), `slugify_target_file_path`, the plan-name regexes, and every CLI flag and subcommand signature unchanged.
5. Update the `slugify_title` docstring to state the four-word cap and the empty-slug refusal.

### Method
- Net addition is one import line, a three-line body, and one message string: about 350 bytes against 4709 bytes of headroom.
- `GenerationError` is the module's existing error type, and `main()` already converts it to exit code 1 with the message on stderr; no new exception class and no new exit code.

### Details
- The refusal must happen before any write, so the `--dry-run` path and `atomic_write_text` stay untouched.
- The module docstring's covered-behavior list needs no structural change; only the `slugify_title` docstring changes.

## Compatibility considerations
- `tools/generate_issue_batch.py` imports `issue_output_path` (line 49) and calls it after its own `_SLUG_RE` (line 57) validated the slug (line 147): normalization is idempotent on those compliant slugs, so its refusal behavior and its fixtures stay as documented (Plan Reference Files).
- `slugify_target_file_path` and its `.`-preserving `_NON_PATH_SLUG_RE` (line 104) are unchanged; the divergence the existing test records stays out of this Plan (Plan `UNK-02`).
- Slug shape changes only for titles that were already non-compliant (`.`-containing, punctuation-bearing, or over four words); every existing compliant title normalizes to the same slug.

## Security considerations
N/A: string normalization of a title that the caller already supplies, no path traversal change (the slug stays one filename component, and separators map to `-`).

## Rollback considerations
N/A: revert the commit; the file's public contract returns to the previous pass-through behavior and no other file depends on the new call.

## Validation plan
`uv run pytest tests/tools/test_generate_workitem.py -q`; `wc -c tools/generate_workitem.py` (must stay below 32768); `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`; `AC-1` and `AC-2` are exercised by the procedure 01 fixtures, which redirect `gw.ISSUES_DIR` into a temporary tree instead of writing into the live `issues/` corpus.

## Completion criteria
- A punctuated or over-long title yields a slug matching `[a-z0-9]+(?:[_-][a-z0-9]+){0,3}` with at most four words, and the document H1 still carries the full title (`AC-1`).
- A title with no ASCII word exits 1 with the rule-naming message and writes no file (`AC-2`).
- Both files named by REQ-005 remain under 32768 bytes with an unmodified baseline (`AC-5`).
- The procedure 01 fixtures pass and no pre-existing fixture in the module changed meaning (`AC-6`).

## Out of Scope
- `tests/tools/test_generate_workitem.py` (procedure 01) and `tools/_workitem_slug_rules.py` (procedure 02).
- `tools/generate_issue_batch.py` and `tools/check_tool_descriptions_sync.py`'s naming rules (reference only).
- `tools/check_module_size_tools_baseline.txt` (never edited).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Import `normalize_issue_slug` and delegate `slugify_title`, raising on an empty slug | Completed | 20261211-182100 | 20261211-182100 | Files: tools/generate_workitem.py |
| 2 | Record `wc -c` before and after and run the tools size gate | Completed | 20261211-182100 | 20261211-182100 | Files: tools/generate_workitem.py wc -c: 28059 before -> 28518 after (+459 B, headroom 4250); check_module_size tools Pass, baseline untouched |
| 3 | Run the module tests and the lint/type sequence (`rules/toolchain.md`) | Completed | 20261211-182100 | 20261211-182100 | Files: tools/generate_workitem.py pytest tests/tools/test_generate_workitem.py -q: 50 passed; ruff+mypy(188 files)+lint-imports(10 kept)+bandit Pass; unit-end full suite: 19274 passed 1 skipped; diff-cover: no scripts/ diff lines (N/A) |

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
- **Requirement ID**: `REQ-001` (canonical slug shape), `REQ-002` (refuse an empty slug), `REQ-005` (stay under the size gate)
- **Source issue**: issues/20261211-104220_toolslug001_validate-issue-filename-slugs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-171702_toolslug001_validate-issue-filename-slugs.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-173605
- **Related target files**: `tools/generate_workitem.py`
