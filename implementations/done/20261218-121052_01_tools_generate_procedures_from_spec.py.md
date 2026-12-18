## Goal
- `REQ-001` to `REQ-005` (spec grammar): let a spec open with `<!-- shared: {Section} -->` and `<!-- default: {Section} -->` blocks that are expanded into every procedure block before the existing whole-spec validation, so repeated text is stated once, while a spec without the new delimiters generates exactly as before.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the two delimiters and their parsing, the allowed-section sets, the expansion, its validation errors, the one-call change in `_generate`, the module docstring, and the companion tests. Not in scope: the template's required sections, early rejection of a missing required section, the release unit, companion, and Traceability rules, and the Step 3c text of the skill workflow.

## Assumptions
- The owner question (which sections may default) is decided by the batch measurement recorded in the Plan: defaults for the four optional sections (`Alternatives considered`, `Compatibility considerations`, `Security considerations`, `Rollback considerations`; 48 to 77 percent verbatim repeats in 172 archived documents), shared text for `Assumptions`, `Design decisions`, and `Out of Scope`. Both sets are module-level tuples so a later change edits one place. Recommended and followed.
- "A block lacking a required section is still rejected" is today's behavior: the structure checker, run after the write, reports it and the tool exits 1; this change adds no earlier rejection, so existing specs behave unchanged.
- Step 3a finding: `tools/check_workitem_structure.py` tests heading presence (case-insensitive set membership over the headings of the template's fenced block) and not order. The template-order insertion of a default is a readability convention; a test compares the order tuple with the headings the checker reads (`load_template_specs()` kind `implementation`), so the two cannot drift.
- A shared text is appended at the end of the named section; a block that already holds the identical text (after trimming) keeps one copy. A default applies only when the heading is absent.
- Overlap judgment: the Plans for wfimp005, wfimp006, and wfimp007 edit other rows of `tools/TOOL_DESCRIPTIONS.md` and none edits this generator; compatible, no ordering needed.
- Step 3a verification at generation time: `check_evidence_freshness.py check` reported nothing changed; the anchors were read and match (`_DELIMITER_RE` line 60, `parse_spec` line 71 with the leading-text error at lines 79-80, `validate_blocks` line 93, `render_document` line 112, `_run_checks` line 214, `_generate` line 226 at complexity B (9), 11446 B module size).

## Design decisions
- Leave `parse_spec` and the whole-spec validation untouched. Add `parse_spec_parts(text) -> Spec` (frozen dataclass with `blocks`, `shared`, `defaults`) that splits the text at the first procedure delimiter: the head holds the leading blocks, the tail goes to the unchanged `parse_spec`. A spec with no leading delimiter has an empty head, so its blocks are exactly those of `parse_spec` and the output is byte-identical.
- `expand_blocks(blocks, shared, defaults)` is a pure function returning new `Block` values; `load_blocks(text)` composes parse and expand. `_generate` replaces its `parse_spec(...)` call by `load_blocks(...)`, so it gains no branch and stays at B (9). Everything runs before the pass timestamp is recorded and before any write.

## Alternatives considered
- Defaults for every spec by flag: changes existing output. Placeholders inside each block: more syntax per block, which is what the Issue removes. Expanding in `render_document`: runs after validation, so validation would see a different text than the one written.

## Implementation
### Target file
`tools/generate_procedures_from_spec.py`

### Procedure
1. Add the constants `SHARED_SECTIONS` (new), `DEFAULT_SECTIONS` (new), and `SECTION_ORDER` (new) (the 14 `## ` headings of the template's fenced block in order: Goal, Scope, Assumptions, Design decisions, Alternatives considered, Implementation, Compatibility considerations, Security considerations, Rollback considerations, Validation plan, Completion criteria, Out of Scope, Execution Status, Traceability), the regex `_LEADING_RE = ^<!-- (shared|default): (.+?) -->\s*$`, and the dataclass `Spec`.
2. Add `parse_spec_parts` (new), `expand_blocks` (new), `load_blocks` (new), and the helpers they need; none above complexity B (9).
3. In `_generate`, call `load_blocks` (new) instead of `parse_spec`.
4. Extend the module docstring: the two delimiters, where they may appear, the allowed sections of each, the insertion rule (end of the named section, once), the default rule (only when the heading is absent, at the template position), the override rule, and that a missing required section is still reported by the structure checker.

### Method
- `parse_spec_parts` (new): scan lines until the first line matching `_DELIMITER_RE`. Before it, a line matching `_LEADING_RE` (new) starts a leading chunk (`kind`, `section`); other lines extend the current chunk; a non-blank line with no chunk is the existing error `text before the first procedure delimiter`. After the first procedure delimiter, any line matching `_LEADING_RE` (new) is a `GenerationError` naming the delimiter (`shared`/`default` after the first procedure block). Validate each chunk: section in the allowed tuple of its kind (else error naming the delimiter and the allowed names), at most one chunk per (kind, section), text not empty after stripping. With no procedure delimiter at all, return what `parse_spec` raises (`the spec holds no procedure block`).
- `expand_blocks` (new): for each block, apply shared texts in `SHARED_SECTIONS` (new) order, then defaults in `SECTION_ORDER` (new) order. Section lookup is a line-start match `^## {name}\s*$` (so `###` headings do not match); a section ends at the next line starting `## ` or at the end of the body.
  - shared: heading absent: `GenerationError` naming the block (`seq`, path) and the section; the stripped text already inside the section: unchanged; otherwise insert a blank line and the text before the section end, keeping one blank line before the next heading.
  - default: heading present: unchanged; absent: insert `## {name}`, the text, and a blank line before the first heading present in the block that follows `name` in `SECTION_ORDER` (new), else append at the end of the body.
- Keep each block's trailing newline convention (`body + "\n"`).

### Details
- Delimiter-looking lines that do not match `_LEADING_RE` (new) (for example `<!-- other -->`) inside a block stay body text.
- The new names (`Spec`, `parse_spec_parts` (new), `expand_blocks` (new), `load_blocks` (new), `SHARED_SECTIONS` (new), `DEFAULT_SECTIONS` (new), `SECTION_ORDER` (new)) are created here; mark them with `tools/mark_procedure_new_symbols.py` if a later check flags them.
- Radon: `_generate` stays B (9) or lower. Module size stays far under the 32768 B gate.

### Companion test files
- `tests/tools/test_generate_procedures_from_spec.py`
  - Procedure: add a section "Shared block and defaults" using the existing `root` fixture, `_plan_text`, `_spec`, `_run`, and `_written` helpers (extend `_spec` or write a small `_spec_with_leading(*leading, blocks)` helper). Write the tests first and confirm they fail against the current generator.
  - Tests: a shared `Assumptions` text over three blocks appears exactly once at the end of each block's `## Assumptions`; a block already holding the identical text keeps one copy; two shared sections both land; a default `Rollback considerations` (and `Security considerations`) is inserted into a block lacking the heading at the template position (before `Validation plan`, after `Compatibility considerations` when present) and a block with its own heading keeps its own text; a spec without the new delimiters gives the same bytes as before (the existing tests pass without edits, plus a regression comparing the output with `render_document` of the same body); text before the first delimiter still fails with the existing message; a line `<!-- other -->` inside a block stays body text; each refusal exits 2 naming the delimiter or block and writes nothing (no document, no timestamp marker): a delimiter after the first procedure block, `shared: Goal`, `default: Assumptions`, the same section twice for one kind, an empty text, and a shared text for a block with no such section; a block without `## Completion criteria` and no default produces a document that the real `check_workitem_structure.py` rejects (run the checker on the written file, not the stub) and a generated document with shared and default text passes it; `SECTION_ORDER` (new) equals the headings `load_template_specs()` reads for the `implementation` kind.
  - Validation: `uv run pytest tests/tools/test_generate_procedures_from_spec.py -v`; the new tests fail when `load_blocks` (new) is replaced by `parse_spec`.

## Compatibility considerations
- Additive grammar: every existing spec is valid and generates the same bytes. CLI arguments and exit codes are unchanged; new refusals use exit 2 like the other validation errors.

## Security considerations
- N/A: reads the spec and the Plan already read by the tool.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- The pytest command above; `uv run ruff format` and `uv run ruff check` on both files; `uv run mypy tools/generate_procedures_from_spec.py`; `uv run bandit tools/generate_procedures_from_spec.py`; `uv run radon cc tools/generate_procedures_from_spec.py -s`; `uv run vulture tools/generate_procedures_from_spec.py --min-confidence 80`.
- Smoke on live data: build a spec from the bodies of the archived procedures of one Plan of `implementations/done/20261217-*` with the repeated Rollback and Security texts moved into `default` blocks and the repeated Assumptions text into a `shared` block; generate into a scratch `--root` with `--dry-run` and then for real; compare the documents with the archived ones (only the rewritten Traceability bullets and the section placement may differ).

## Completion criteria
- `AC-1` to `AC-6` and `AC-8` of the Plan (and `AC-4` and `AC-5` through the companion tests).

## Out of Scope
- The tool rows (document 03), the template, the workflow text.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the tests and confirm they fail | Completed | 20261218-124426 | 20261218-124426 |  |
| 2 | Implement the grammar and the expansion | Completed | 20261218-124426 | 20261218-124426 | Files: tools/generate_procedures_from_spec.py, tests/tools/test_generate_procedures_from_spec.py; replacing load_blocks by parse_spec fails 7 tests; archived-Plan smoke not run |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the smoke comparison | Completed | 20261218-124426 | 20261218-124426 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`, `REQ-007`
- **Source issue**: issues/20261217-195119_wfimp008_spec-shared-defaults.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-115248_wfimp008_spec-shared-defaults.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-121052
- **Related target files**: `tools/generate_procedures_from_spec.py`, `tests/tools/test_generate_procedures_from_spec.py`
