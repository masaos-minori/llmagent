## Goal
- Set the `skills/issue-to-plan/workflow.md` ceiling in `tools/check_skill_size_baseline.txt` to the new file size by editing that one line (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tools/check_skill_size_baseline.txt` only.

## Assumptions
- Row 2 is implemented first. Do not run `check_skill_size.py --update-baseline`: it rewrites every entry to its current size (for example `skills/code-implementation/workflow.md` 42112 to 40181) and drops the header comments (verified in Step 3 on a copy).
- The size to record is `wc -c skills/issue-to-plan/workflow.md` after row 2.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 10 unchanged, 0 changed); the cited lines were re-read in Step 3a and hold.
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan only adds two rows, a compatible overlap.

## Design decisions
- One line changes; the header comments and every other entry stay.

## Alternatives considered
Use `--update-baseline`, rejected for the reasons above.

## Implementation
### Target file
`tools/check_skill_size_baseline.txt`

### Procedure
Edit the line `skills/issue-to-plan/workflow.md\t42533` to the new size.

### Method
Use Edit; the separator is a tab.

### Details
Replace `skills/issue-to-plan/workflow.md` TAB `42533` with the same path, a TAB, and the byte count printed by `wc -c skills/issue-to-plan/workflow.md`.

## Compatibility considerations
N/A: the size gate reads the file; a lower ceiling only tightens it.

## Security considerations
N/A: data file.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `git diff tools/check_skill_size_baseline.txt` shows one changed line.
- `uv run python tools/check_skill_size.py` exits 0 and `--headroom skills/issue-to-plan/workflow.md` reports headroom 0 against the new ceiling.

## Completion criteria
The entry equals the file size, no other line changed, and the size check passes.

## Out of Scope
- Any other entry or comment; `--update-baseline`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the one baseline line | Completed | 20261129-140500 | 20261129-140500 | Edited the one baseline line: skills/issue-to-plan/workflow.md 42533 -> 40965 (did not run --update-baseline) |
| 2 | Check the diff and run `check_skill_size.py` | Completed | 20261129-140500 | 20261129-140500 | git diff shows one changed line; check_skill_size passes with headroom 0 |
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
- **Requirement ID**: `REQ-004` (lower the ceiling)
- **Source issue**: issues/20261127-120111_flowopt013_step0-load-reduction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-124242_flowopt013_step0-load-reduction.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-134650
- **Related target files**: `tools/check_skill_size_baseline.txt`
