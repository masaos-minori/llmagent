## Goal
- `REQ-001` (one checklist for created and cited names): write the rules of `(new)`, cited names, line citations, and placeholders once in the template.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `## Notes on filling sections` part, outside the fenced skeleton.

## Assumptions
- `tools/generate_workitem.py` reads only the fenced block and the structure checker reads its `## ` headings; the Notes part is not generated into documents. No document cites the two replaced bullets by name (checked with `rg`).
- The import rule is the real one: a line-leading import statement is checked when the text ends after it, a `#` comment follows, or a heading follows; wording of the other places is `issues/20261218-102245_stale002_import-coverage-wording.md`.

## Design decisions
- One `###` subsection with four groups replaces the bullets "Target file that this document creates" and "Marking what the procedure creates"; every sentence of theirs that states a rule moves into it. The Companion test files bullet stays: it defines a structure, and the checklist points to it for the companion `(new)`.

## Alternatives considered
- N/A: placement under Notes is fixed by the Plan.

## Implementation
### Target file
`templates/implementation-procedure.md`

### Procedure
1. Remove the two bullets (about lines 132-136 and 160-169).
2. At the end of `## Notes on filling sections` add `### Names a procedure creates or cites` with the four groups of Method.

### Method
- Group 1, names this document creates: a symbol or an import statement goes in backticks followed by (new) in parentheses; a target path in `### Target file` (and a companion's path) is followed by (new). The detector then skips the existence check of that name or file, requires the containing directory of a created file, reports a created file that already exists, and skips line citations that resolve to it. A name or target that is absent and not marked is reported as stale and aborts the cycle. `tools/mark_procedure_new_symbols.py` marks backticked symbol names only; imports and target paths are marked by hand.
- Group 2, names that only another Plan's unexecuted procedures create: write them in plain words without backticks. A name that an earlier-`seq` procedure of the same Plan marks (new) is resolved by the detector, which prints a `resolved from sibling` line, so no Assumptions note is needed (`--sibling-order any` and `--no-siblings` change this).
- Group 3, line citations: cite a line that exists in the file now; a backticked path earlier in the same paragraph or list item scopes a bare line citation; a file this document creates has no lines.
- Group 4, placeholders: a backticked identifier with an underscore is read as a symbol; `<name>` and `{seq}` are not; do not write a placeholder as an import statement. An import is checked as one only when a statement starts a line (after an optional list marker and backtick) and the text ends after it, a `#` comment follows, or a heading follows; a sentence that merely mentions an import is not checked.

### Details
- Keep the template at or near its present size (9331 B; limit 20480 B); the checklist replaces two bullets.

## Compatibility considerations
- N/A: guidance text outside the generated skeleton.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skills_references.py`; `uv run python tools/check_skill_size.py`; `uv run python tools/check_skill_size.py --headroom templates/implementation-procedure.md`; `rg -n "Marking what the procedure creates|Target file that this document creates" .` shows no outside citation; `uv run pytest tests/tools/test_check_metadata_field_policy.py -q`.

## Completion criteria
- `AC-1` of the Plan: exactly one checklist subsection with four groups, both bullets gone, every rule sentence present, references check passes.

## Out of Scope
- The fenced skeleton, the Companion test files bullet, and other Notes bullets.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the two bullets and add the checklist | Completed | 20261218-110142 | 20261218-110205 | Files: templates/implementation-procedure.md; two bullets replaced by the checklist; no outside citation of either |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261218-113720 | 20261218-113720 | N/A: documentation-only change; replaced by run_validation_gates.py (pass), check_module_size/check_skill_size/check_skills_references/check_tool_descriptions_sync as applicable |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261217-195114_wfimp003_new-marker-guidance.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-101325_wfimp003_new-marker-guidance.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-102835
- **Related target files**: `templates/implementation-procedure.md`
