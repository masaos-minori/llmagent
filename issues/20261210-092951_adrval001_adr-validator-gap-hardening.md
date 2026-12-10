# Close the reproduced detection gaps in the ADR matrix parser, the internal link check, and the quality-rule exemptions

## Priority
Medium

## Summary
Three docs checkers have detection gaps that were reproduced or read directly from source: the ADR invariant matrix parser mishandles escaped pipes and silently drops rows with a wrong cell count, the internal link check ignores every link that contains a `/` and keys documents by basename, and four `check_docs_quality.py` rules are exempted by incidental words on a line. Make each gap report a finding, with fixtures that fail before the fix, without rejecting formally preserved ADR history.

## Background
- Reproduced this cycle with `tools._adr_matrix_core`: `_split_row(r"| a \| b | c |")` returns three cells (`['a \\', 'b', 'c']`) instead of two, because it splits on every `|` (`tools/_adr_matrix_core.py:87-88`) (Operationally observed).
- Reproduced: for an `### Automated Tests` table whose rows have two, three, and four cells under a three-column header, `_body_automated_tests_rows` returns only the correctly shaped row, because it filters with `if len(cells) == len(header)`; the short row and the long row produce no finding (`tools/_adr_matrix_core.py:127-131`) (Operationally observed). The index matrix reader skips a row with fewer than two cells in the same silent way (`tools/_adr_matrix_core.py:192-196`) (Explicit in code).
- `check_broken_internal_links` builds `paths_by_name = {f.name: f ...}` over `docs/**/*.md` and skips any link whose file part contains `/` ("relative paths outside docs/ are out of scope"), so nested-directory and `../` links are never checked, and two documents with the same basename would collapse into one entry (`tools/_docs_consistency_lib.py:128`, `:158-159`) (Explicit in code). No duplicate basename exists at depth two today (Operationally observed), so the second part is a latent risk, not a current failure.
- `tools/check_docs_quality.py` applies two exemptions to the custom rules loaded from `config/doc_quality_rules.json`: a line containing any word of `_HISTORICAL_MARKERS` (`legacy`, `historical`, `archive only`, `resolved`, `was:`, `removed`) is exempt (`:60`, `:762-764`), and a line containing `/session ` is exempt (`:768`). Four rules still use the default exemption: `stale_db_consistency_command`, `stale_rag_tool_names`, `bare_mcp_server_filename`, and `stale_db_rag_slash_commands`; the other six set `exempt_historical_context` to false (Explicit in code and config).
- These are detection-risk findings. All validators pass on the current corpus: `check_adr_invariant_matrix.py`, `check_adr_reference.py`, `check_adr_authority.py`, `check_docs_content_policy.py --strict`, and `check_compat_shims.py --check-removed-names --check-doc-symbols` exit 0 at HEAD (Operationally observed). They do not prove the corpus is wrong.
- Already covered elsewhere and excluded here: the memory documentation gate Plan (memc006, now archived; its procedures are under `implementations/20261210-085517_*`) narrows `is_historical_line` and the bare-filename pattern in `tools/_docs_consistency_lib.py`, and updates the ADR Index INV-20/21/22 verification cells. The governed ADR cleanup path (the `adr-history-cleanup` marker in `tools/check_adr_preservation.py`, tests `test_removal_with_the_marker_has_no_issue`) already exists, so no cleanup mechanism is requested here.

## Problem
A malformed invariant table or a broken nested link can pass the gates unnoticed, and a stale command line can escape a quality rule only because it contains a word such as `removed` or the text `/session `. The gates then report success without having checked the thing they claim to check.

## Reason for Change
The Document Guide and ADR Index are rebuilt from these tables, and the quality rules are the guard against stale operator commands. A gap stays invisible until the stale content causes a wrong action, and no gap has a pinned test today. Timing is not urgent: nothing fails now.

## Implementation Intent
Make each reproduced gap a reported finding and pin it with a negative fixture and a positive fixture. Treat a row whose cell count differs from the header as a finding rather than dropping it, respect `\|` when splitting cells, resolve a link that contains a path against the linking document's directory, and key documents by repository-relative path. Replace the whole-line word exemption with an exemption that applies only where history is intended (for example a table row of a documented rename mapping), keeping approved ADR records and generated blocks exempt. Do not change the severity of any existing rule unless a fixture shows it is required.

## Target Files or Areas
- `tools/_adr_matrix_core.py`
- `tools/check_adr_invariant_matrix.py`
- `tools/_docs_consistency_lib.py`
- `tools/check_docs_quality.py`
- `tests/tools/test_check_adr_invariant_matrix.py`
- `tests/tools/test_check_docs_quality.py`
- `tests/tools/test_check_docs_consistency_checks.py`
- `docs/00_governance/governance_04_documentation-checks.md`

## Required Changes
- Reproduce each gap first with a failing fixture: escaped pipe, wrong cell count (short and long), missing header column, empty matrix, a nested-directory link, a `../` link, an anchor on a nested link, two documents with one basename, and a stale command line carrying an incidental history word or `/session `.
- Report a malformed matrix row and an empty or missing matrix as findings; keep the existing empty-`Implementation` and missing-column findings unchanged.
- Resolve links that contain `/` relative to the linking document, flag a missing target as an error, and report a basename collision instead of collapsing it.
- Narrow the `_HISTORICAL_MARKERS` and `/session ` exemptions of `check_docs_quality.py`, and keep the protected ADR record positions exempt.
- Add positive and negative tests for every changed rule, and state in `governance_04_documentation-checks.md` what each changed check now detects.

## Constraints
- `tools/_docs_consistency_lib.py` is also a target of the memc006 Plan (different functions: `is_historical_line` and `_BARE_MD_FILENAME_RE`); the edits must not touch those, and the two changes must be applied in one order, not in parallel.
- Approved decisions, invariants, approval records, pending amendments, and `AUTO-GENERATED` blocks are not weakened or newly rejected; `tools/check_adr_preservation.py` behavior is unchanged.
- The current corpus must still pass every changed checker, or each new finding on it must be listed as a separate item rather than fixed in this change.
- `tools/` module size baselines (`tools/check_module_size_tools_baseline.txt`) only shrink: a changed tool that sits at its baseline cannot grow, so the plan for each file must measure bytes first.
- Docs edits follow `skills/DESIGN.md` Docs content policy; write the English text for `docs/`.

## Acceptance Criteria
- Each reproduced gap has a fixture that fails before the change and passes after it.
- A malformed matrix row (wrong cell count), an escaped pipe that changes the cell count, an empty matrix, a broken nested or `../` link, and a basename collision each produce a finding with file and line.
- A stale command line containing only an incidental history word is reported by the four default-exempt rules; a documented rename mapping row and an approved ADR record are not.
- `uv run python tools/check_adr_invariant_matrix.py`, `check_docs_quality.py`, `check_docs_consistency.py` for every domain, and `check_docs_content_policy.py --strict` still exit 0 on the current corpus, or each new corpus finding is recorded as a follow-up.
- `uv run python tools/run_validation_gates.py --full` passes.

## Testing Expectations
- Unit tests with focused fixtures in the three test modules named above, each pinning one rule with a positive and a negative case.
- Mutation check: revert one fix at a time and confirm its fixture fails.
- Run the ADR and docs checkers listed above on the live corpus and record commands and exit codes.
- Tools size gate: `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`.

## Documentation Impact
`docs/00_governance/governance_04_documentation-checks.md` states what the matrix parser, the link check, and the quality-rule exemptions now detect, as behavior and boundaries only. `tools/TOOL_DESCRIPTIONS.md` is updated only if a documented tool behavior changes. No ADR text changes.

## Out of Scope
- `is_historical_line` and the bare-filename pattern in `tools/_docs_consistency_lib.py` (memc006).
- The ADR Index INV-20/21/22 verification cells (memc006).
- Any change to `tools/check_adr_preservation.py` or the history-cleanup marker.
- Correcting the content of any ADR or governance document.
- Links to files outside `docs/` that are not Markdown.

## Dependencies
- Depends on `implementations/20261210-085517_01_tools__docs_consistency_lib.py.md` (sequencing only): the memc006 procedure edits `tools/_docs_consistency_lib.py` too; implement this issue after that procedure is `Completed` so the link-check change builds on its result.
- Re-verify the line numbers above against current source after that Plan lands.

## Unresolved Questions
- Whether `check_adr_invariant_matrix.py` already reports an empty or missing matrix through a path other than `_matrix_rows` (`Needs confirmation`; the helper returns an empty list silently, the caller was not traced).
- Whether the corpus contains a link with a path part that is currently broken and would become a new error (`不明`; to be measured by the first fixture run, then listed separately).
- Which rename-mapping row shape the `/session ` exemption was meant to protect; the replacement rule needs one agreed example (`不明`).

## AI Implementation Instruction
Reproduce first and record each result as reproduced or not reproducible; fix only reproduced gaps. Keep the diff to the target files. Do not edit `is_historical_line` or `_BARE_MD_FILENAME_RE`. Do not change a rule's severity or the checkers' exit-code contract without a fixture that requires it. Measure the byte size of each changed tool before editing, and stop and report when a change would push a baselined tool above its recorded ceiling. Run the checkers on the live corpus and report commands and exit codes, listing any new finding instead of fixing the document.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261210-092951
- **Related target files**: `tools/_adr_matrix_core.py`, `tools/check_adr_invariant_matrix.py`, `tools/_docs_consistency_lib.py`, `tools/check_docs_quality.py`, `tests/tools/test_check_adr_invariant_matrix.py`, `tests/tools/test_check_docs_quality.py`, `tests/tools/test_check_docs_consistency_checks.py`, `docs/00_governance/governance_04_documentation-checks.md`
