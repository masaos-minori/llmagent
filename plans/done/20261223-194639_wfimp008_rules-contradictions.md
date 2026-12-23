## Goal
- Stale or conflicting statements in the shared rules say one thing each.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Trimming rules, pipeline-skill contradictions, any change of a rule's intent.
- **Dependencies**: ordering only, listed in `Depends on`.
- **Depends on**: plans/20261223-194615_wfimp004_trim-always-loaded-rules.md | phase all | both edit section 2 of `rules/toolchain.md`

## Background
Verification confirmed items 1, 2, and 4 of the Issue; items 3 and 5 are already scoped and need one sentence each.

## Problem
An AI can follow a removed mechanism, pick either of two status vocabularies, or stall on an unstated threshold.

## Reason for Change
These rules are on every run or are rarely reread.

## Implementation Intent
Keep `rules/ai-execution.md` as the status vocabulary; define the asking threshold; state the two scopes.

## Requirements
- `REQ-001`: `rules/persisted-schema-change.md` instructs nothing that uses the removed registry.
- `REQ-002`: The final-report status is defined once and cited.
- `REQ-003`: `AGENTS.md` states when to ask: two readings would change the target or the output; otherwise record the chosen reading and continue.
- `REQ-004`: The line-number rule names work items as exempt, and section 2 of the toolchain points to the pyright condition.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/persisted-schema-change.md` | Modify the items, finding table, and recipe step that use the registry. | The registry was removed. | REQ-001; AC-1 | `rules/persisted-schema-change.md` Historical note, items 2-7, finding table (checked in Step 2) | N/A: documentation | Verified |
| `rules/workflow-lifecycle.md` | Modify `Validation Reporting` to cite the shared status line. | It defines a second vocabulary. | REQ-002; AC-2 | `rules/ai-execution.md` Progress Reporting; lifecycle Validation Reporting (checked in Step 2) | N/A: documentation | Verified |
| `AGENTS.md` | Modify Global Rule 4 by adding the threshold. | The threshold is unstated. | REQ-003; AC-3 | `AGENTS.md` lines 19 and 27 (checked in Step 2) | N/A: documentation | Verified |
| `skills/DESIGN.md` | Modify the line-number rule with one exemption sentence. | Work items cite `file:line`. | REQ-004; AC-4 | `skills/DESIGN.md` No source-code line numbers (checked in Step 2) | N/A: documentation | Verified |
| `rules/toolchain.md` | Modify section 2 with a pointer for pyright. | The condition lives only in the lint skill. | REQ-004; AC-4 | `skills/python-lint-typecheck/workflow.md` Step 6 (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-192402_wfimp008_rules-contradictions.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n 'migration step|registry' rules/persisted-schema-change.md` returns only the Historical note.
- `AC-2` (`REQ-002`): `rg -n 'Status: ' rules` shows one vocabulary and one citation.
- `AC-3` (`REQ-003`): Rule 4 carries the threshold and keeps the stop-and-ask duty above it.
- `AC-4` (`REQ-004`): Both sentences are present.

## Tests
- `REQ-001`, `REQ-002`: the `rg` commands above.
- `REQ-003`, `REQ-004`: diff review.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Byte counts and timings are from this host on 2026-12-23 and serve as comparison values.
- Shared with Plan wfimp001 (`rules/toolchain.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp003 (`rules/toolchain.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp004 (`rules/toolchain.md`): sequencing: this Plan comes after it.
- Shared with Plan wfimp007 (`rules/workflow-lifecycle.md`): compatible: the two edit different rows, sections, or sentences.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/persisted-schema-change.md` | Modify | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `rules/workflow-lifecycle.md` | Modify | Low | 3 | High (96% single author) | not applicable (not rsynced) |
| `AGENTS.md` | Modify | Low | 4 | High (97% single author) | not applicable (not rsynced) |
| `skills/DESIGN.md` | Modify | Low | 1 | High (93% single author) | not applicable (not rsynced) |
| `rules/toolchain.md` | Modify | Low | 16 | High (98% single author) | not applicable (not rsynced) |

## Design
Status: `Completed | Awaiting approval | Blocked`; `Awaiting approval` applies only when a rule requires the user's approval. The pre-archival report cites it and drops `Validated`. `AGENTS.md` is the owner's top-level policy: the wording above is the recommended option, and the owner reviews that hunk before it is committed. Schema items are rewritten to the fingerprint and recreate procedure the Historical note describes; the recipe applies the changed DDL to the scratch database.

## Implementation steps
1. **Phase 1: Rewrite the schema rule**
   - [ ] Rewrite the schema rule (REQ-001; `rules/persisted-schema-change.md`)
2. **Phase 2: Unify the status line**
   - [ ] Unify the status line (REQ-002; `rules/workflow-lifecycle.md`)
3. **Phase 3: Add the threshold and get the owner's review**
   - [ ] Add the threshold and get the owner's review (REQ-003; `AGENTS.md`)
4. **Phase 4: Add the two scope sentences**
   - [ ] Add the two scope sentences (REQ-004; `skills/DESIGN.md`, `rules/toolchain.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `rules/persisted-schema-change.md` | Unit | `uv run python tools/check_skills_references.py` | pass | Not run on host: recorded at implementation |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: The threshold lets the AI proceed where the owner wanted a question. → **Mitigation**: the owner reviews the wording, and target-changing readings always require a question.
- **Risk**: Removing schema items drops a still-valid check. → **Mitigation**: rewrite each item to the current mechanism instead of deleting it unless it is only about the registry.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the schema rule | Completed | — | 20261223-213227 |  |
| 2 | Unify the status line | Pending | — | — | |
| 3 | Add the threshold and get the owner's review | Pending | — | — | |
| 4 | Add the two scope sentences | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-213215_01_rules_persisted-schema-change.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-213215_02_rules_workflow-lifecycle.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-213215_03_AGENTS.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-213215_04_skills_DESIGN.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-213215_05_rules_toolchain.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-192402_wfimp008_rules-contradictions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-194639
- **Evidence revision**: aa0a1742a0dedcfdeb4d606b32050354eae92932
- **Related target files**: `rules/persisted-schema-change.md`, `rules/workflow-lifecycle.md`, `AGENTS.md`, `skills/DESIGN.md`, `rules/toolchain.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `rules/persisted-schema-change.md` | 1 | AC-1 | rg check | Confirmed by repository evidence |
| REQ-002 | Required Changes | `rules/workflow-lifecycle.md` | 2 | AC-2 | rg check | Confirmed by repository evidence |
| REQ-003 | Unresolved Questions | `AGENTS.md` | 3 | AC-3 | owner review of the diff | Derived from confirmed evidence |
| REQ-004 | Required Changes | `skills/DESIGN.md` | 4 | AC-4 | text review | Confirmed by repository evidence |
| REQ-004 | Required Changes | `rules/toolchain.md` | 4 | AC-4 | text review | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-213215 -->
