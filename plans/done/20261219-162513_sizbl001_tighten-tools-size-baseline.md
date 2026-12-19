# Plan: Tighten the tools module-size baseline after the shrinks

## Goal
- Re-record the improved entries in `tools/check_module_size_tools_baseline.txt` at their measured current byte sizes through the checker's own update path, so the recorded ceilings equal the accepted state and small regrowths can no longer pass silently as grandfathered.

## Priority
Low

## Scope
- **In-Scope**: rewriting the baseline file via the documented `tools/` invocation with `--update-baseline`; verifying the resulting diff touches only the five improved size values; confirming the `tools/` gate run reports OK with no `IMPROVED BASELINE ENTRIES` section; committing only the baseline file.
- **Out-of-Scope**: splitting or refactoring any baselined `tools/` file to bring it under the 32768 B limit; any change to `tools/check_module_size.py` behavior or limits; the `scripts/` baseline (`tools/check_module_size_baseline.txt`) and the docs and skills size baselines.
- **Dependencies**: the completed stale002 plan recorded this tightening as its UNK-03 follow-up and excluded it as outside its wording batch; its `--update-baseline` restraint was that plan's own constraint and does not bind here (`plans/done/20261219-081239_stale002_import-coverage-wording.md`, closed — no ordering dependency).
  - **Depends on**: N/A: none

## Background
- The `tools/` size gate keeps grandfathered ceilings in `tools/check_module_size_tools_baseline.txt` (7 entries); a baselined file that shrank is reported as `IMPROVED BASELINE ENTRIES ... tighten with --update-baseline` but does not fail (`tools/check_module_size.py`, verified this cycle).
- Live run this cycle at HEAD `23e9375d569b1e6e7556eb7ab9b0b45b260e54e9` (`uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`): five improved entries — `check_compat_shims.py` 35814 to 35513 B, `check_docs_consistency.py` 40574 to 40515 B, `check_docs_quality.py` 34267 to 33789 B, `detect_stale_references.py` 43077 to 43072 B, `generate_reference_table.py` 53657 to 53651 B — and two unchanged entries (`_adr_authority_core.py` 36464 B, `check_canonical_source_conflicts.py` 39537 B, both measured equal to their recorded values). The Issue's four-entry list was recorded at HEAD `2c87388b8`; `detect_stale_references.py` shrank afterwards in commit `23e9375d5` (verified with `stat` and `git log`, Step 2).
- `tools/check_module_size.py --update-baseline` rewrites the baseline from the current over-limit set and `write_baseline` keeps comment notes through `tools/_baseline_notes.write_with_notes` (header, trailing notes, and note blocks attached to the entry they preceded; verified by reading the code, Step 2). The baseline file currently carries no comment lines (7 plain `relpath\tsize` lines, `cat`, Step 2).

## Problem
Five baseline entries overstate their file's accepted size by 5 to 478 B. While they stay loose, the same amount of new growth in those files passes silently as grandfathered instead of failing the gate.

## Reason for Change
A minutes-long hygiene task whose cost only grows if deferred: each later edit can add drift that a future re-baseline would have to fold in without a fresh decision.

## Implementation Intent
Use the checker's own documented update path scoped to the exact `tools/` hook invocation (`--scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt --update-baseline`), verify the resulting file changes only the five size values, and commit only the baseline file. If the rewrite touches anything beyond the five size values, revert and re-record only those five lines from measured `stat` sizes.

## Requirements
- `REQ-001`: Re-record the baseline through `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt --update-baseline`, after confirming from the tool itself that the path preserves notes and leaves unchanged entries' values identical (already confirmed this cycle; re-confirm if the tool has changed at implementation time).
- `REQ-002`: Verify the resulting diff changes only the five improved size values (`check_compat_shims.py`, `check_docs_consistency.py`, `check_docs_quality.py`, `detect_stale_references.py`, `generate_reference_table.py`); every entry equals its file's measured size and the entry count stays 7. If the diff touches anything else, revert and re-record only the five lines from `stat` sizes.
- `REQ-003`: Re-run the `tools/` hook invocation `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` and confirm it reports OK with no `IMPROVED BASELINE ENTRIES` section and no violation lines.
- `REQ-004`: Commit only `tools/check_module_size_tools_baseline.txt` with a message naming the five tightened entries; no `tools/` source file is edited.

## Implementation Target Files
**Freeze status**: Frozen
Amended 2026-12-19 (editorial): Phase 1 item 1 now cites `tools/check_module_size_tools_baseline.txt` standalone so the step-mapping checker recognizes the modification; no scope or behavior change

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_module_size_tools_baseline.txt` | Modify: re-record five improved entries at their measured current byte sizes | Live run at HEAD reports five improved entries (35814 to 35513, 40574 to 40515, 34267 to 33789, 43077 to 43072, 53657 to 53651 B) and two unchanged entries (checked in Step 2) | REQ-001 to REQ-003 / AC-1, AC-2 | `tools/check_module_size_tools_baseline.txt` (7 entries), `tools/check_module_size.py` (`--update-baseline` at line 133, `write_baseline` at line 90) | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` (hook form, `.pre-commit-config.yaml:157`) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_module_size.py` | Run-only source of the update path and the improved-entry report; MUST NOT be edited (issue Out-of-Scope) | REQ-001, REQ-003 |
| `tools/_baseline_notes.py` | `write_with_notes` comment-preservation rule that REQ-001's pre-run confirmation relies on | REQ-001 |
| `.pre-commit-config.yaml` | The hook-scoped `tools/` invocation form (lines 156-160) the plan copies verbatim for both update and verification runs | REQ-001, REQ-003 |

## Acceptance Criteria
- AC-1: Every baseline entry equals its file's current byte size (`REQ-001`, `REQ-002`).
- AC-2: The `tools/` size-check run reports OK with no `IMPROVED BASELINE ENTRIES` section (`REQ-003`).
- AC-3: CI, which runs the same gate, is green (`REQ-003`, `REQ-004`).

## Tests
- The `tools/` invocation of `tools/check_module_size.py` (its pre-commit/CI hook form) is the verification; no source tests are affected (issue Testing Expectations).
- `git diff --stat` plus line-by-line review of the baseline file confirms only the five size values changed (REQ-002, AC-1).

## Documentation Impact
- N/A: no documentation states these sizes; `rg -ln "check_module_size_tools_baseline" docs/` returns no file (checked in Step 2).

## Assumptions
- The update path rewrites from the current over-limit set, so all seven entries are re-emitted; the two unchanged entries re-emit at their identical values and the entry count stays 7 (measured values equal recorded values for both, Step 2).
- No `tools/` file newly crosses the 32768 B limit between this verification and the commit; REQ-002's diff check catches it if it does (entry count must stay 7).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? |
|---|---|---|---|---|
| UNK-01 | Whether the Issue's four-entry improved list is still current (it was recorded at HEAD `2c87388b8`) | None: resolved from repository evidence in Step 2 | Resolved: live run at HEAD `23e9375d569b1e6e7556eb7ab9b0b45b260e54e9` reports five improved entries; `detect_stale_references.py` shrank afterwards in that commit; the Plan tightens five entries | False |
| UNK-02 | Whether `--update-baseline` preserves baseline comment notes and leaves other entries' values unchanged (issue Constraint requires determining this from the tool before running) | None: resolved from repository evidence in Step 2 | Resolved: `write_baseline` keeps the header, trailing notes, and note blocks with their entries via `tools/_baseline_notes.write_with_notes` (`tools/check_module_size.py:90-101`); the file currently has no comment lines | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_module_size_tools_baseline.txt` | Modify | Low (gate ceiling values only) | 1 | High | N/A: not deployed |

## Design
Path A: single-file data change with the checker itself as the update mechanism. The chosen update path is the tool's own `--update-baseline` invoked exactly in the documented hook form scoped to `tools/`, never the default `scripts/` invocation — running the update without `--scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` would rewrite the `scripts/` baseline instead, which is out of scope. The manual alternative (re-record five lines from `stat` sizes) is the mandated fallback when the rewrite diff touches anything beyond the five values (issue AI Implementation Instruction). Consumer scan: the baseline file is read only by `tools/check_module_size.py` (`load_baseline`) and referenced by name in the pre-commit hook and `rules/tool-gates.md`; tightening values affects no test, tool, or docs file.

## Implementation steps
1. **Phase 1: Re-record and verify the baseline**
   - [ ] Run `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt --update-baseline` to rewrite `tools/check_module_size_tools_baseline.txt` (REQ-001).
   - [ ] Confirm with `git diff` that only the five size values changed and the entry count stays 7; otherwise revert (`git checkout -- tools/check_module_size_tools_baseline.txt`) and re-record only the five lines from measured `stat` sizes (REQ-002).
   - [ ] Run the hook-form check and confirm OK with no `IMPROVED BASELINE ENTRIES` section and no violations (REQ-003).
2. **Phase 2: Commit**
   - [ ] Commit only the baseline file with a message naming the five tightened entries (REQ-004).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/check_module_size_tools_baseline.txt` | Gate run (hook form) | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | `OK - no new violations (7 baselined module(s) at or below their recorded size)` and no `IMPROVED BASELINE ENTRIES` section |
| `tools/check_module_size_tools_baseline.txt` | Diff review | `git diff -- tools/check_module_size_tools_baseline.txt` and `stat -c '%s'` per file | Exactly five value-only line changes; every recorded size equals the measured size |
| Whole Plan | Commit scope and CI | `git show --stat HEAD` after the commit; CI gate | Only the baseline file in the commit; CI green |

## Risks
- **Risk**: running `--update-baseline` in the wrong invocation form rewrites the out-of-scope `scripts/` baseline → **Mitigation**: copy the hook invocation verbatim (`.pre-commit-config.yaml:157`); the commit-scope check (REQ-004) and the diff review (REQ-002) catch any stray change before commit.
- **Risk**: a `tools/` file newly over the limit between verification and commit would be silently folded into the rewrite as a new entry → **Mitigation**: REQ-002 requires the entry count to stay 7 and the diff to touch only the five values; any other change triggers revert and manual five-line re-recording.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Re-record and verify the baseline | In Progress | — | — |  |
| 2 | Phase 2: Commit | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-182303_1_tools_check_module_size_tools_baseline.txt.md | 1 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261219-110502_sizbl001_tighten-tools-size-baseline.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261219-081239_stale002_import-coverage-wording.md` (UNK-03 follow-up)
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-162513
- **Evidence revision**: 23e9375d569b1e6e7556eb7ab9b0b45b260e54e9
- **Related target files**: `tools/check_module_size_tools_baseline.txt`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes item 1; Constraint (update-path behavior determined from the tool) | `tools/check_module_size_tools_baseline.txt` | Phase 1 | AC-1 | hook-form `check_module_size.py --update-baseline` run | Explicit in issue |
| REQ-002 | AI Implementation Instruction (diff touches only size values) | `tools/check_module_size_tools_baseline.txt` | Phase 1 | AC-1 | `git diff` review plus `stat` per file | Explicit in issue |
| REQ-003 | Required Changes item 2; Acceptance Criteria | `tools/check_module_size_tools_baseline.txt` | Phase 1 | AC-2, AC-3 | hook-form `check_module_size.py` run | Explicit in issue |
| REQ-004 | Constraints (commit touches only the baseline file); AI Implementation Instruction | `tools/check_module_size_tools_baseline.txt` | Phase 2 | AC-3 | `git show --stat HEAD` after the commit | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-182303 -->
