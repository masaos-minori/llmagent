## Goal
- The rules loaded with every code change are at least 30 percent smaller, with every rule intact.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Commands, thresholds, section numbering, the mypy hook entry, `rules/tool-gates.md`.
- **Dependencies**: ordering only, listed in `Depends on`.
- **Depends on**: plans/20261223-194609_wfimp003_one-full-suite-command.md | phase all | both rewrite sections 6 and 7 of `rules/toolchain.md`

## Background
`rules/toolchain.md` (18282 B) and `rules/coding.md` (7256 B) are loaded together, 25538 B in total.

## Problem
A large part is dated measurement narrative and text needed only for some tasks.

## Reason for Change
The tokens are spent on every cycle and the narrative goes stale.

## Implementation Intent
Keep commands and one-line rules; keep the mypy evidence only in `NC-022`; move conditional text to conditional files.

## Requirements
- `REQ-001`: The mypy and timing narratives become one-line rules, and `NC-022` holds the reason the flag stays.
- `REQ-002`: Impact radius and Documentation consistency move to a conditional file, and `routing.md` says when to load them.
- `REQ-003`: The conditional parts of `rules/coding.md` move to a conditional file with a stated trigger.
- `REQ-004`: No rule is dropped, section numbers 1-9 stay, and every reference resolves.
- `REQ-005`: The always-loaded set is at most 17876 B (30 percent below 25538 B).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify by removing narrative and moving two sections. | It holds history and conditional text. | REQ-001, REQ-002, REQ-004, REQ-005; AC-1, AC-2, AC-4, AC-5 | `rules/toolchain.md` sections 2 and 8, impact radius, Documentation consistency (checked in Step 2) | N/A: documentation | Verified |
| `rules/toolchain-extras.md` | Modify by receiving the moved sections. | It is the conditional companion file. | REQ-002; AC-2 | `rules/toolchain-extras.md`; `rules/toolchain.md` Additional checks (checked in Step 2) | N/A: documentation | Verified |
| `rules/coding.md` | Modify by replacing conditional sections with a pointer and trigger. | Deprecation, sign-off, and Bandit text apply to few tasks. | REQ-003, REQ-005; AC-3, AC-5 | `rules/coding.md` section headings (checked in Step 2) | N/A: documentation | Verified |
| `rules/coding-conditional.md` | Create the file that receives the conditional coding rules. | No conditional coding file exists. | REQ-003; AC-3 | `ls rules/` (checked in Step 2) | N/A: documentation | Verified |
| `routing.md` | Modify `Conditional load`. | It must say when the moved text loads. | REQ-002, REQ-003; AC-2, AC-3 | `routing.md` Always load and Conditional load (checked in Step 2) | N/A: documentation | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify the `NC-022` entry. | Its Source File, Section, and Line Number point at removed text. | REQ-001; AC-1 | `NC-022` entry fields (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-192358_wfimp004_trim-always-loaded-rules.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rules/toolchain.md` says to run mypy as written and names `NC-022`; the entry carries the mtime and size reason and a current source reference.
- `AC-2` (`REQ-002`): `routing.md` names the trigger for both moved sections.
- `AC-3` (`REQ-003`): Each moved coding rule appears verbatim in the new file.
- `AC-4` (`REQ-004`): `uv run python tools/check_skills_references.py` reports no finding.
- `AC-5` (`REQ-005`): `wc -c rules/coding.md rules/toolchain.md` totals at most 17876.

## Tests
- `REQ-001` to `REQ-003`: a per-section table of where each removed line went, in the commit message.
- `REQ-004`, `REQ-005`: the reference check and `wc -c`.

## Documentation Impact
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`: the `NC-022` entry only.

## Assumptions
- Byte counts and timings are from this host on 2026-12-23 and serve as comparison values.
- Shared with Plan wfimp001 (`rules/toolchain.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp003 (`rules/toolchain.md`): sequencing: this Plan comes after it.
- Shared with Plan wfimp008 (`rules/toolchain.md`): sequencing: it comes after this Plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify | Low | 16 | High (98% single author) | not applicable (not rsynced) |
| `rules/toolchain-extras.md` | Modify | Low | 3 | High (100% single author) | not applicable (not rsynced) |
| `rules/coding.md` | Modify | Low | 4 | High (96% single author) | not applicable (not rsynced) |
| `rules/coding-conditional.md` | Create | Low | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `routing.md` | Modify | Low | 9 | High (97% single author) | not applicable (not rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | 55 | High (100% single author) | not applicable (rsynced) |

## Design
Expected savings: mypy narrative about 2.8 KB, section 8 timing narrative about 1.6 KB (keep the three commands), impact radius 1.1 KB, Documentation consistency 0.6 KB, `repo_scan` rationale 0.7 KB, and the coding Deprecation, sign-off, and Bandit sections 1.6 KB: about 8.4 KB against 7.7 KB needed. Type-coercion and Logging stay in `rules/coding.md` because any code change may need them. Text is moved or deleted verbatim, not paraphrased. `rules/toolchain-extras.md` gets no other edit.

## Implementation steps
1. **Phase 1: Shorten the narratives and update `NC-022`**
   - [ ] Shorten the narratives and update `NC-022` (REQ-001, REQ-004, REQ-005; `rules/toolchain.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`)
2. **Phase 2: Move the two toolchain sections and add the trigger**
   - [ ] Move the two toolchain sections and add the trigger (REQ-002; `rules/toolchain-extras.md`, `routing.md`)
3. **Phase 3: Split the coding rules**
   - [ ] Split the coding rules (REQ-003, REQ-005; `rules/coding.md`, `rules/coding-conditional.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `rules/toolchain.md` | Unit | `uv run python tools/check_skills_references.py` | pass | Not run on host: recorded at implementation |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: A rule inside a narrative paragraph is deleted with it. → **Mitigation**: list each sentence of a removed paragraph as rule or evidence before deleting.
- **Risk**: A moved rule is no longer loaded when needed, for example the sign-off gates. → **Mitigation**: the triggers name plan writing, deprecation, and Bandit findings explicitly.
- **Risk**: A new rules file is missed by a checker's file list. → **Mitigation**: run the full gate set and `check_skills_references.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Shorten the narratives and update `NC-022` | Completed | — | 20261223-212831 |  |
| 2 | Move the two toolchain sections and add the trigger | Pending | — | — | |
| 3 | Split the coding rules | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-212818_01_rules_toolchain.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-212818_02_rules_toolchain-extras.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-212818_03_rules_coding.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-212818_04_rules_coding-conditional.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-212818_05_routing.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-212818_06_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-192358_wfimp004_trim-always-loaded-rules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-194615
- **Evidence revision**: aa0a1742a0dedcfdeb4d606b32050354eae92932
- **Related target files**: `rules/toolchain.md`, `rules/toolchain-extras.md`, `rules/coding.md`, `rules/coding-conditional.md`, `routing.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `rules/toolchain.md` | 1 | AC-1, AC-2, AC-4, AC-5 | byte count and diff review | Confirmed by repository evidence |
| REQ-002 | Required Changes | `rules/toolchain.md` | 1 | AC-1, AC-2, AC-4, AC-5 | reference check | Explicit in issue |
| REQ-004 | Constraints | `rules/toolchain.md` | 1 | AC-1, AC-2, AC-4, AC-5 | reference check | Explicit in issue |
| REQ-005 | Acceptance Criteria | `rules/toolchain.md` | 1 | AC-1, AC-2, AC-4, AC-5 | wc -c | Confirmed by repository evidence |
| REQ-002 | Required Changes | `rules/toolchain-extras.md` | 2 | AC-2 | reference check | Explicit in issue |
| REQ-003 | Required Changes | `rules/coding.md` | 3 | AC-3, AC-5 | reference check | Explicit in issue |
| REQ-005 | Acceptance Criteria | `rules/coding.md` | 3 | AC-3, AC-5 | wc -c | Confirmed by repository evidence |
| REQ-003 | Required Changes | `rules/coding-conditional.md` | 3 | AC-3 | reference check | Explicit in issue |
| REQ-002 | Required Changes | `routing.md` | 2 | AC-2, AC-3 | reference check | Explicit in issue |
| REQ-003 | Required Changes | `routing.md` | 2 | AC-2, AC-3 | reference check | Explicit in issue |
| REQ-001 | Required Changes | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1 | AC-1 | byte count and diff review | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-212818 -->
