## Goal

- Record in `docs/00_governance/governance_04_documentation-checks.md` section 4 which stage of `check_compat_shims.py` needs the whole tree and why, the corrected timing baseline (`24.58 s` tool run, `25.04 s` hook run against the Issue's unreproducible `19.83 s`), and the hook-trigger versus CI-scan asymmetry measured at the current HEAD (`REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: section 4 (`docs/00_governance/governance_04_documentation-checks.md:92-122`, the `### 4. Backward Compatibility Check` heading through the paragraph before `### 5`), and only the sentences of the `GV-017` paragraph (`:292-299`) that would become false after the checker changes.
- Out of scope: `rules/tool-gates.md` row 40 (procedure `20261213-222718_07`), every other section of this governance document, and `docs/00_index.md` (its mapping to this document already exists at `docs/00_index.md:88`).

## Assumptions

- Section 4 is the row `docs/00_index.md` maps documentation-check work to (Plan `Documentation Impact`), so the whole-tree reason belongs there rather than in a new document or a new section.
- The `GV-017` paragraph (`:292-299`) already names the three enforcement points, including the `Backward Compatibility Check` workflow, so the CI fact the Issue states incorrectly is already recorded and needs only consistency, not a new claim.
- The counts to write must be re-measured at execution time (`Phase 6` of the Plan), not copied from this document: at `06fdd8112` the hook's `files:` regex matches 1,465 tracked paths (1,464 of them files the tool scans — `tools/compat_exceptions.toml` matches the regex but is neither `.py` nor `.md`) while the tool's default scan set is 1,638 files, so 174 scanned files are checked in CI yet never trigger the hook.
- This document carries no measured-timing precedent today (`rg "measured|seconds" ` reports none in it), so any number written here must carry its commit and date so a later reader can tell a measurement from a rule.
- The document is not a covered instruction file (`tools/check_skill_size.py:53-60` covers `rules/*.md`, not `docs/`), so no byte ceiling applies to this row.

## Design decisions

- Add one labelled block inside section 4, after the existing `**Scanned directories:**` list, named `**Why the scan cannot be narrowed:**` with one bullet per stage: `check_doc_symbols` (resolves doc references against `scripts/` through `repo_root`, so it cannot be scoped at all), the compat-pattern loop and the AST stages (whole-tree because a leftover can appear in any scanned file, and the corpus has 0 findings, so a narrowed scan would silently drop coverage), and the removed-name stage (`docs/*.md` across the tree). Each bullet states the measured share of the wall time rather than an adjective.
- Record the asymmetry as a measured fact with both numbers and the reason they differ (the hook's `files:` regex versus the tool's default scan set), and state which set is narrower — the hook's — so a reader understands CI is the broader gate, not the weaker one.
- Record the timing baseline as a dated measurement line, superseding `plans/done/20261212-214456_hookperf001_hook-and-suite-timing.md`'s `19.83 s`: the `24.58-24.76 s` tool run and `24.95-25.11 s` hook run with the commit and date, plus what the Plan's change moved them to after `Phase 7` re-measures them. Do not write a target ("under 12 s") as if it were an observation. Correction found at execution time: the `19.83 s` figure must be named without the archived plan path, because `config/doc_quality_rules.json` `history_marker_in_active_doc` reports any `plans/done/` reference in an active document as an ERROR, and the supersession phrasing itself is a separate ERROR pattern, so the line states the irreproducibility as a current fact and leaves the archival pointer in the Plan.
- Keep the existing `**Removed-name reintroduction detection**` subsection and its two detection cases untouched: `REQ-004` forbids changing what is checked, and this row's whole-tree explanation must not read as a proposal to change it.

## Alternatives considered

- Extending the `GV-017` paragraph (`:292-299`) with the timing and asymmetry: rejected — that paragraph is about merge blocking and enforcement points, and putting measurements there would mix a rule with a measurement and lengthen the paragraph the merge policy depends on.
- A new section in this document for checker cost: rejected — section 4 is already the checker's section, `docs/00_index.md:88` already maps work here, and a new section would need new cross-reference and table-of-contents work (`docs/00_governance/governance_02_documentation-metadata.md` link rules).
- Recording the numbers only in the Plan and leaving the document untouched: rejected — `REQ-007` and `AC-6` exist precisely because an unreproducible baseline in an archived Plan is not a durable record.
- Writing the numbers without a commit or date: rejected — this document has no measurement convention, so an undated number becomes a stale claim the moment the corpus changes, and 15 `tools/` files were deleted between the Plan's own measurement and `06fdd8112`.

## Implementation
### Target file
`docs/00_governance/governance_04_documentation-checks.md` (modify)

### Procedure
1. Re-measure at execution time and record the raw numbers before writing any prose: the tool's default scan-set file count and line count, the number of tracked paths matching the hook's `files:` regex, the intersection with the scan set, and the AST anchor-hit count over `.py` files in the scan set.
2. Insert the `**Why the scan cannot be narrowed:**` block after the `**Scanned directories:**` list (`:96-101` at `06fdd8112`), one bullet per stage with the measured share, and a closing sentence naming which of the two enforcement sets is narrower.
3. Insert a dated measurement line stating the reverified tool and hook wall times and that the `19.83 s` figure in `plans/done/20261212-214456_hookperf001_hook-and-suite-timing.md` is superseded, then add the post-change wall times once `Phase 7` has measured them.
4. Read the `GV-017` paragraph (`:292-299`) and change only a sentence that the checker change makes false; if none is false, leave the paragraph untouched and say so in the commit message.
5. Run the consistency gates and record their output (`rules/tool-gates.md` row for documentation consistency, plus `check_doc_symbols` through the checker).

### Method
- Compute the two counts with commands that are re-runnable at execution time, and put the numbers, not the commands, in the document: the scan-set count is what `main()` builds (`tools/check_compat_shims.py:713-725`), and the hook trigger count comes from the `files:` regex at `.pre-commit-config.yaml:36-41` applied to `git ls-files`.
- Cite source lines in the wrapped form this repository's checks read (`path:LINE`, per `docs/00_governance/governance_04_documentation-checks.md` conventions and `tools/check_procedure_line_citations.py`), and re-verify each citation after the edit, because the line numbers quoted here (`:92-122`, `:292-299`) shift when this document grows. A line that carries a citation may carry no other backtick identifier, or the identifier must fall inside the cited range, so put the citation on the bullet's first line and the explanation on the continuation lines.
- Keep every backticked function reference a name actually defined under `tools/` (`derive_anchors`, `live_patterns`, `run_files`, `check_doc_symbols`, `check_removed_name_reintroduction`): `check_doc_symbols` drops names defined under `tools/` (`tools/check_compat_shims.py:306-336`), so an invented name is the only way that stage can flag this row.
- Follow `rules/skill-runtime.md` "Current behavior" phrasing: describe what the tool does now, and mark measurement statements as measurements with their date and commit.

### Details
- Write the stage shares as a short table or a bullet list with the same stage names the code uses (`check_compat_patterns`, the AST stages, `check_removed_name_reintroduction`, `check_adr_prohibited_patterns`, `check_leftover_phrases`, `check_doc_symbols`), so a reader can map each number to a function.
- Name the asymmetry's members concretely (the `tools/*.py` files beyond the two the hook's regex names, `scripts/eventbus/README.md`, `tools/TOOL_DESCRIPTIONS.md`) rather than only the count, so the claim is checkable by a reader without re-running anything.
- Do not introduce a `Needs confirmation` marker in this document for the timing figures: `governance_03_issue-and-uncertainty-management.md` requires registration in the centralized inventory, and section 3 of this document (`:86-89`) already states that resolved items must not leave markers behind.
- Do not add cross-document links beyond the existing ones in this document's frontmatter; `### 22. Cross-Area Reference Validation` (`:303`) already governs link validity and this row needs no new link.

## Compatibility considerations

- `check_doc_symbols` runs on every `docs/**/*.md` file, so this row's added text is itself checked by the tool it documents; keep the wording free of removed names presented in current tense (`check_removed_name_reintroduction` is opt-in, and the hook passes it, so this row is checked in every commit that touches `docs/`).
- The counts recorded here must match the state at the commit that lands the row: `REQ-004` keeps the scan set unchanged, so the only drift risk is other work changing the corpus between measurement and commit — re-run the counts in the same session as the commit.
- `rules/tool-gates.md` row 40 carries the short version of this reason (procedure `20261213-222718_07`); the two must agree in substance, so write this section first and derive the gate row's wording from it.
- No `deploy/deploy.sh` change: `docs/` is rsynced and no `scripts/` or `config/` file is touched.

## Security considerations

- N/A: documentation-only change. The integrity risk is recording an unreproducible measurement as fact, which the dated-measurement convention in `Design decisions` is the mitigation for.

## Rollback considerations

- Delete the added block and restore the touched sentences; nothing in the code depends on this document, so a revert is safe in isolation. If procedure `20261213-222718_07` is kept, its gate-row wording must be reverted or rewritten too, so the gate table does not point at a reason the governance document no longer states.

## Validation plan

- `uv run python tools/run_validation_gates.py` — exit 0 (`AC-6`, and the row in this Plan's `Validation plan` for this target).
- `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols` — `All checks passed`, exit 0, proving the new prose does not trip the removed-name or symbol stages.
- `uv run python tools/check_procedure_line_citations.py` (and the documentation-consistency commands `rules/tool-gates.md` names for `docs/` edits) — exit 0, with every `path:LINE` citation in the new text verified.
- `uv run pre-commit run --all-files` — exit 0 (`whole gate set` row of the Plan's `Validation plan`).
- Manual read-back: section 4 names a whole-tree reason per stage, the `backward-compat-check.yml` CI point, the corrected baseline with its date and commit, and the trigger-versus-scan asymmetry with both counts (`AC-6`).

## Completion criteria

- Section 4 states, per stage, why the whole tree is required, with the measured shares recorded at execution time (`AC-6`, `REQ-007`).
- The corrected `24.58 s` / `25.04 s` baseline is recorded with its commit and date, and the superseded `19.83 s` figure is named as superseded.
- The trigger-versus-scan asymmetry is recorded with both counts re-measured at execution time, and it agrees with `rules/tool-gates.md` row 40's shorter claim.
- The consistency gates and the checker itself pass with the new text in place.

## Out of Scope

- `rules/tool-gates.md` (procedure `20261213-222718_07`), all code rows (procedures `20261213-222718_01` to `20261213-222718_03`), `tools/TOOL_DESCRIPTIONS.md` (procedure `20261213-222718_04`), and `tests/tools/test_check_compat_shims.py` (procedure `20261213-222718_05`).
- `plans/done/20261212-214456_hookperf001_hook-and-suite-timing.md` and every other archived Plan or Issue document: they are historical records this row supersedes, not files to edit.
- Sections 1-3 and 5-22 of this governance document, and `docs/00_index.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-measure the scan-set, hook-trigger and AST anchor-hit counts and record them | Completed | 20261214-092000 | 20261214-092000 | Re-measured at execution time on the current tree, commit 62bfeb160 on 2026-12-14, with a re-runnable probe kept at /tmp/opencode/row6_measure.py. Scan set as main() builds it, 1,641 files and 505,761 lines, 1,460 .py and 181 .md. The hook files regex matches 1,467 tracked paths, 1,466 of them scanned, the exception is tools/compat_exceptions.toml, which matches the regex but is neither .py nor .md. 175 scanned files never trigger the hook, 173 tools/*.py beyond the two tool files the regex names, plus scripts/eventbus/README.md and tools/TOOL_DESCRIPTIONS.md. 120 of the 1,460 .py files contain an AST anchor. The plan's recorded figures at 06fdd8112 were 1,464 triggered and 1,638 scanned with 174 never triggered, so the corpus moved by 3 files while the shape of the asymmetry is the same, and the new helper module is itself one of the never-triggered tool files, which is why the block names it. |
| 2 | Add the whole-tree reason block with per-stage shares to section 4 | Completed | 20261214-092100 | 20261214-092100 | Block inserted after the Scanned directories list with one bullet per stage and its measured share of the serial stage total of 4.05 s, check_compat_patterns 1.34 s at 33 percent, check_removed_name_reintroduction 0.97 s at 24 percent, the three AST rules 0.85 s at 21 percent, check_adr_prohibited_patterns 0.34 s at 8 percent, check_leftover_phrases 0.26 s at 6 percent, check_doc_symbols 0.25 s at 6 percent, plus file read 0.04 s. The closing sentence names the hook set as the narrower one, so the CI scan reads as the broader gate. Two wording constraints were found during this step. The citation checker requires that every backtick identifier on a citing line fall inside the cited range, so the citation sits on the bullet's first line and the explanation on the continuation lines. And the shared parse is attributed to the first AST rule that runs it, so the AST share is stated for the three rules together rather than per rule. |
| 3 | Add the dated, corrected timing baseline and name the superseded figure | Completed | 20261214-092200 | 20261214-092200 | Dated measurement line added. Baseline as the plan recorded it, tool 24.58 s and hook 25.04 s measured 2026-12-13 at 06fdd8112, with the repeats 24.95-25.11 s, and the 19.83 s figure named as not reproducible. Post-change measurements at the current commit, tool 1.67 s and hook 1.92 s on two repeats each, findings identical, so both plan targets of 11 s and 12 s are met. One deviation from the procedure, the line names the 19.83 s figure without the archived plan path, because config/doc_quality_rules.json reports any plans/done reference in an active document as an ERROR under the Current-Specification-Only policy, and supersession phrasing is a separate ERROR pattern, so the line states the irreproducibility as a current fact and the archival pointer stays in the plan. |
| 4 | Check the `GV-017` paragraph and change only what became false | Completed | 20261214-092300 | 20261214-092300 | Read the GV-017 paragraph. Nothing in it became false, the hook entry and both opt-in flags are unchanged, the workflow still runs the checker, and the validation-gates row still runs it without the opt-in flags, so the paragraph is untouched and this is stated in the commit message. The only thing the change added is the --jobs default, which the paragraph does not mention and the CI step does not pass, so it inherits the new default with no claim to rewrite. |
| 5 | Run the consistency gates, the checker and the citation verifier | Completed | 20261214-092400 | 20261214-092400 | Validation, all exit 0. run_validation_gates.py over the 14 changed files. check_docs_quality.py clean on the new text, which is what forced the wording change recorded in Step 3. check_procedure_line_citations.py reports no findings on the document, six citations verified against the current source. check_docs_structure.py clean. The checker itself with both opt-in flags reports All checks passed, so the new prose trips neither the pattern stages nor the symbol stage. pre-commit run --all-files exit 0. check_docs_consistency.py has no governance domain, so the domain command does not apply to this file, and no cross-document link was added, which is why the link rules need no run here. |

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
- **Requirement ID**: `REQ-007` (the whole-tree requirement and the corrected record), `REQ-004` (the reason is documentation of an unchanged check)
- **Source issue**: `issues/20261212-215343_compatshim001_check-compat-shims-costs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-162301_compatshim001_check-compat-shims-costs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-222718
- **Related target files**: `docs/00_governance/governance_04_documentation-checks.md`
