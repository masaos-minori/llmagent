## Goal

Re-record the five improved entries in the `tools/` module-size baseline at their measured current byte sizes through the checker's own update path, so the recorded ceilings equal the accepted state (`REQ-001` to `REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tools/check_module_size_tools_baseline.txt` — five size values rewritten by the hook-form `--update-baseline` run.
- Out of scope: any `tools/` source file edit (the checker is run-only); the `scripts/` baseline (`tools/check_module_size_baseline.txt`); the docs and skills size baselines; splitting or refactoring any baselined file.

## Assumptions

- The update path rewrites from the current over-limit set, so all seven entries re-emit; the two unchanged entries (`_adr_authority_core.py` 36464 B, `check_canonical_source_conflicts.py` 39537 B) re-emit at identical values and the entry count stays 7 (Plan `Assumptions`, measured at HEAD `23e9375d5`).
- `write_baseline` preserves comment notes through `tools/_baseline_notes.write_with_notes` (header, trailing notes, and note blocks attached to their entries, `tools/check_module_size.py` lines 90-101); the baseline file currently carries no comment lines (7 plain `relpath\tsize` lines), so note preservation is moot but verified before the run (`REQ-001` constraint, Plan UNK-02 resolved).
- Re-confirm the tool's update-path behavior if `tools/check_module_size.py` changed after the Plan's evidence revision (`REQ-001`).

## Design decisions

- Run the checker's own update path copied verbatim from the documented hook invocation (`.pre-commit-config.yaml:157`): `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt --update-baseline`. The default invocation without `--scripts-dir tools --baseline ...` would rewrite the out-of-scope `scripts/` baseline (Plan `Risks`).

## Alternatives considered

- Manual re-recording of the five lines from `stat -c '%s'` sizes: kept as the mandated fallback only if the update-path diff touches anything beyond the five size values (Plan `Design`); not the primary path because the checker's own rewrite is the documented mechanism.

## Implementation
### Target file
`tools/check_module_size_tools_baseline.txt`

### Procedure
1. Pre-confirm the update-path behavior by reading `tools/check_module_size.py` (`write_baseline` at lines 90-101) and `tools/_baseline_notes.py` (`write_with_notes`) unless unchanged since the Plan's evidence revision (`REQ-001`).
2. Run the hook-form update: `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt --update-baseline` (`REQ-001`).
3. Review `git diff -- tools/check_module_size_tools_baseline.txt`: exactly five value-only line changes (`check_compat_shims.py` 35814 to 35513, `check_docs_consistency.py` 40574 to 40515, `check_docs_quality.py` 34267 to 33789, `detect_stale_references.py` 43077 to 43072, `generate_reference_table.py` 53657 to 53651 B), the two unchanged entries identical, entry count 7 (`REQ-002`).
4. If the diff touches anything else: `git checkout -- tools/check_module_size_tools_baseline.txt` and re-record only the five lines from measured `stat -c '%s'` sizes (`REQ-002`).
5. Run the hook-form check without the flag: `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` and confirm OK with no `IMPROVED BASELINE ENTRIES` section and no violation lines (`REQ-003`).

### Method
No source edit: the target file changes only through the checker's `--update-baseline` write path; the executor only runs commands and reviews the diff.

### Details
- The measured sizes are the Plan's live-run record at HEAD `23e9375d5`; if HEAD has moved and a listed file changed size since, the update run re-records the then-current measured sizes — the completion check is "recorded equals measured at execution time", not equality with the Plan's numbers (`AC-1`).
- The baseline file is read only by `tools/check_module_size.py` (`load_baseline`) and referenced by name in `.pre-commit-config.yaml` (lines 156-160) and `rules/tool-gates.md`; tightening values affects no test, tool, or docs file (Plan `Design` consumer scan).

## Compatibility considerations

- The tightened ceilings make previously grandfathered growth fail the gate; that is the intent. No test asserts the old baseline values (Plan `Tests`); CI runs the same hook-form gate (`AC-3`).

## Security considerations

N/A: a recorded-size ceiling data file; no input, secret, or network surface.

## Rollback considerations

`git checkout -- tools/check_module_size_tools_baseline.txt` (pre-commit) or `git revert` of the single-file commit.

## Validation plan

- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` — `OK - no new violations (7 baselined module(s) at or below their recorded size)` with no `IMPROVED BASELINE ENTRIES` section (`AC-2`).
- `git diff -- tools/check_module_size_tools_baseline.txt` plus `stat -c '%s'` per file — exactly five value-only line changes; every recorded size equals its measured size (`AC-1`).

## Completion criteria

- Every baseline entry equals its file's current byte size, the gate run reports OK with no improved-entries section, and the entry count is 7 (`AC-1`, `AC-2`).

## Out of Scope

- Committing the baseline file (Plan Phase 2 is the Plan-level step; the executor's commit scope is `REQ-004`: only this file); `tools/check_module_size.py` behavior or limits; the `scripts/` baseline; refactoring any baselined file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the hook-form `--update-baseline` re-record (`REQ-001`) | Completed | 2026-12-19 | 2026-12-19 | Step 0 pre-confirm satisfied by `git log 23e9375d5..HEAD -- tools/check_module_size.py tools/_baseline_notes.py`: no commits, update path unchanged; measured sizes equal the Plan's live-run record; "Baseline written: 7 entries" |
| 2 | Diff-review the five value-only changes; revert-and-manual path if not (`REQ-002`) | Completed | 2026-12-19 | 2026-12-19 | `git diff`: exactly the five value-only changes (35814->35513, 40574->40515, 34267->33789, 43077->43072, 53657->53651), the two unchanged entries identical, 7 entries; manual fallback not needed |
| 3 | Run the hook-form check and confirm OK with no improved-entries section (`REQ-003`) | Completed | 2026-12-19 | 2026-12-19 | "OK - no new violations (7 baselined module(s) at or below their recorded size)", no `IMPROVED BASELINE ENTRIES` section, exit 0 |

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
- **Requirement ID**: `REQ-001` to `REQ-003` (re-record, diff-verify, and re-check the tools size baseline)
- **Source issue**: issues/20261219-110502_sizbl001_tighten-tools-size-baseline.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-162513_sizbl001_tighten-tools-size-baseline.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-182303
- **Related target files**: `tools/check_module_size_tools_baseline.txt`
