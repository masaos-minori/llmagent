## Goal
- Add the several-Plans paragraph to "Batch mode (plan batch)" of `skills/code-implementation/workflow-edge.md` (`REQ-001` to `REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `skills/code-implementation/workflow-edge.md` only.

## Assumptions
- Owner decision 2026-11-29: sharing across Plans is accepted under the four conditions.
- Size (checked in Step 3a): 15160 B, limit 20480 B, headroom 5320 B; the paragraph is 794 B.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 7 unchanged, 0 changed); the cited lines were re-read in Step 3a and hold.
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan only adds two rows, a compatible overlap.

## Design decisions
- Place the paragraph after the "Explicit exceptions" bullets so the single-Plan text stays the default above it.
- No existing sentence changes.

## Alternatives considered
Rewrite the "Explicit exceptions" bullets, rejected: the Issue keeps the single-Plan text as the default.

## Implementation
### Target file
`skills/code-implementation/workflow-edge.md`

### Procedure
One Edit on `skills/code-implementation/workflow-edge.md`.

### Method
Use Edit with old text copied exactly.

### Details
Insert, after the bullet that ends `diff-cover gate, and Step 7 only; every other step and gate completes per member.` and a blank line, and before `Per member, in `seq` order:`, this paragraph followed by a blank line:
**Several Plans in one run.** Consecutive plan batches of one session may share the one full-suite run and diff-cover gate when: (1) no member Plan changes a file under `scripts/` or `config/`; (2) every member's targeted tests passed in its own cycles; (3) each member's changed-file list is in its Notes (Step 3d); and (4) the shared run starts after the last member of the last Plan finished Steps 1-6, Plans in filename order. A failure is attributed by matching the failing test's module and the modules it imports against the Notes lists; a failure that matches no list, or the lists of more than one Plan, is reported as `Blocked` for the shared run and asked about (Question policy), never rolled back on a guess. When a condition does not hold, each Plan batch runs its own full suite.

## Compatibility considerations
N/A: text only; the heading `### Batch mode (plan batch)` is unchanged, so `workflow.md` still cites it.

## Security considerations
N/A: instruction text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom skills/code-implementation/workflow-edge.md` (below 20480 B), `check_skills_references.py`, `check_skills_heading_cycles.py`; review the diff.

## Completion criteria
The paragraph states the four conditions, the attribution rule with the stop-and-ask outcome, and the per-Plan fallback; the existing text is unchanged; the checks pass.

## Out of Scope
- The release-unit batch mode; the diff-cover threshold; `workflow.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Insert the paragraph | Completed | 20261129-140500 | 20261129-140500 | Inserted the several-Plans paragraph into skills/code-implementation/workflow-edge.md (+796 B, file 15956 B) |
| 2 | Run the three skill checkers and review the diff | Completed | 20261129-140500 | 20261129-140500 | skill checkers pass; below 20480 B; diff review: one paragraph added |
| 3 | N/A: no test | Completed | 20261129-140500 | 20261129-140500 | N/A: no test; full suite 16583 passed; 3 failed and 25 errors in tests/eventbus/test_eventbus_auth.py (schema fixture: missing table retention_participants), reproduced on origin/master e0acbdd3e without this change, so unrelated |
| 4 | N/A: no documentation | Completed | 20261129-140500 | 20261129-140500 | N/A: no documentation |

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
- **Requirement ID**: `REQ-001` to `REQ-003` (the paragraph), `REQ-004` (size)
- **Source issue**: issues/20261127-120110_flowopt012_cross-plan-suite-run.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-123659_flowopt012_cross-plan-suite-run.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-134649
- **Related target files**: `skills/code-implementation/workflow-edge.md`
