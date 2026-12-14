## Goal

- Update the `check_ci_results.py` command bullet in `rules/toolchain-extras.md`'s "Scheduled CI Result Check - Operational Notes" section so the operational record names the per-commit options procedure `20261214-083443_01` adds (`--commit`, `--wait`, `--interval`, `--timeout`) and their exit semantics, consistent with the `tools/TOOL_DESCRIPTIONS.md` row (procedure 03) and the tool's actual behavior (`AC-7`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-read the target file immediately before editing. Measured 2026-12-14: 2,398 B, ceiling 20,480 B (`check_skill_size.py --headroom`), headroom 18,082 B. The section's command bullet spans the lines starting `- Command: \`uv run python tools/check_ci_results.py\`` through the sentence ending `See the \`check_ci_results.py\` entry in \`tools/TOOL_DESCRIPTIONS.md\`.`
- The `gh` authenticated status line above the bullet dates from 2026-11-21; this cycle re-verified `gh` works (`gh run view 49086513064 --json status,conclusion,jobs` returned real data), but refreshing that status line's date is not required by this Plan and only the command bullet is edited.
- The unmatched-selector exit `2` and the bounded-wait exit `1` are the procedure 01 `Assumptions` decisions; the Plan's `AC-4` and `AC-5` pin the wait and baseline behaviors this bullet records.

## Design decisions
- Extend the existing command bullet in place and add one short per-commit bullet after it; do not restructure the section or touch the schedule/owner/delivery/disable bullets, which this Plan does not change.
- Keep the wording register of the section: command line, defaults in parentheses, exit-code equivalences, then the read-only allowlist sentence. The allowlist sentence already covers the new queries (`run list`, `run view` only) and stays as it is.

## Alternatives considered
- Add a new section for the per-commit mode: rejected — the tool gains one mode, not a second operational identity; one section with two bullets keeps the recheck runbook readable.
- Document the polling values as fixed text without defaults: rejected — `--interval 30`/`--timeout 1200` are the operator-facing defaults an operator must know to run the wait command (Plan design decision D5; UNK-02 recommended values).

## Implementation
### Target file
`rules/toolchain-extras.md`

### Procedure
- One in-place edit of the command bullet plus one appended per-commit bullet inside the section.

### Method
- In the existing bullet, keep the defaults parenthetical for the recent-run mode and append to the exit-code sentence: in per-commit mode exit `0` = the resolved run is green; `1` = it is not green or is still unfinished at the `--timeout` bound; `2` = additionally an unmatched `--commit` selector or a malformed known-failure baseline.
- Add the bullet: `- Per-commit mode: \`uv run python tools/check_ci_results.py --commit <sha-or-prefix>\` prints one run's state, failed jobs with failed step names, failed tests grouped by error text with counts, failed \`pre-commit\` hook ids, and \`known\`/\`not in baseline\` marks. \`--wait\` polls a still-running run until \`--timeout\` (default 1200 s) at \`--interval\` (default 30 s).`

### Details
- Keep the cross-reference sentence pointing at the `tools/TOOL_DESCRIPTIONS.md` entry (procedure 03 updates that row in the same commit chain).
- Do not cite line numbers of other files in the new text (`detect_stale_references.py` line-citation rule).

## Compatibility considerations
- `tools/check_skill_size.py` caps this file at 20,480 B with no baseline row; the addition is roughly 400 B against 18,082 B headroom, so no baseline row is needed (measured this cycle).
- The row in `tools/TOOL_DESCRIPTIONS.md` and this bullet describe the same tool and must land in the same commit chain as the tool change itself (procedures 01-03); `tools/check_tool_descriptions_sync.py` and Plan `AC-7` compare the records with the behavior.
- `docs/00_index.md` maps no documentation task scope to `rules/` operational notes; no `docs/*.md` file changes (this Plan's Verification row names only the two record files).

## Security considerations
- Documentation only. The bullet must keep stating the tool is read-only with the fixed allowlist; it must not document any write-capable `gh` usage, because none exists (`REQ-004`).

## Rollback considerations
- Revert this bullet together with the tool and inventory row; pure documentation.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom rules/toolchain-extras.md` — within ceiling (`AC-7`).
- `uv run python tools/detect_stale_references.py rules/toolchain-extras.md` — no new stale findings (the tool paths cited by the section still exist).
- `uv run python tools/check_tool_descriptions_sync.py` — exit 0 after the paired row edit (procedure 03).
- Consistency review against procedure 01's final `--help` output: option names and default values written in the bullet match the parser's defaults (`AC-7`).

### Verification corrections applied this cycle
- Size correction: the addition measured 773 B rather than the roughly 400 B this document recorded, so headroom is 17,309 B after the edit against the recorded 18,082 B before it; the 2,398 B pre-edit size and the 20,480 B ceiling both re-measured clean and no baseline row is needed.
- Deviation recorded: the applied bullet names the baseline file as `tools/known_test_failures_baseline.txt`, which the Method bullet did not name, and adds a sentence for the unmatched-selector exit `2` that Method left inside the exit-code equivalences.
- Formatting note: the read-only allowlist sentence was re-wrapped to keep the section's line width; its words are unchanged, and the schedule, owner, delivery-channel, and disable bullets plus the 2026-11-21 authentication status line are byte-identical.

## Completion criteria
- The section names `--commit`, `--wait`, `--interval` (default 30), `--timeout` (default 1200), the per-commit exit `0`/`1`/`2` semantics including `unfinished` at the bound, the grouped failure report, hook ids, and `known`/`not in baseline` marks; the file stays under the 20,480 B ceiling; the schedule/owner/delivery/disable bullets are byte-identical.

## Out of Scope
- `tools/check_ci_results.py` (procedure 01), `tests/tools/test_check_ci_results.py` (procedure 02), `tools/TOOL_DESCRIPTIONS.md` (procedure 03).
- The section's schedule, owner, delivery-channel, and disable-method bullets; the 2026-11-21 `gh` authentication status line; and recurring-task activation, which is an owner action.
- `docs/*.md` (no mapped task scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261214-154500 | 20261214-154500 | command bullet extended plus one per-commit bullet |
| 2 | Add or update tests per Validation plan | Completed | 20261214-154500 | 20261214-154500 | gate-validated documentation, no new test node |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261214-154500 | 20261214-154500 | skill size within ceiling, gates Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261214-154500 | 20261214-154500 | companion is procedure 03 |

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
- **Requirement ID**: `AC-4`, `AC-5`, `AC-7` (`REQ-001` to `REQ-006` describe the behavior this note records)
- **Source issue**: `issues/done/20261213-170615_ciresult001_ci-results-per-commit.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-000614_ciresult001_ci-results-per-commit.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-083443
- **Related target files**: `rules/toolchain-extras.md`
