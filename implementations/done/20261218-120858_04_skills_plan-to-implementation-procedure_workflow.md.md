## Goal
- `REQ-006` (Step 3a text): name the `--drift` report in Step 3a in place of the sentence that only says the tool prints each cited line, without making the file larger.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the one sentence of Step 3a that starts "For claims cited as `path:LINE`". Not in scope: Step 4 (wfimp005 and wfimp006 edit it) and every other paragraph.

## Assumptions
- The file is at its ceiling (headroom 0 B at the time of generation), so the new sentence must not be longer than the old one plus bytes cut from the same paragraph. The Plans for wfimp005 (Step 4, byte-neutral) and wfimp006 (Step 4, shorter) may land first; measure the live size, not 33891.
- Compatible with those Plans: different paragraphs; the baseline row is set from the live size by whichever lands last.

## Design decisions
- Replacement idea: "For claims cited as `path:LINE`, run `uv run python tools/check_plan_citations.py {plan_path} --drift` first: it reports each citation as `at`, `near`, `far`, `absent`, or `unchecked` by the symbol in its cell and exits 1 on drift (without it, read the lines)." Shorten the wording until the byte count is not above the before value.

## Alternatives considered
- N/A: one sentence.

## Implementation
### Target file
`skills/plan-to-implementation-procedure/workflow.md`

### Procedure
1. Record `wc -c` of the file as the before value.
2. Replace the sentence (locate with `rg -n "For claims cited as" skills/plan-to-implementation-procedure/workflow.md`).
3. Record `wc -c` again: not above the before value. If it is above, cut filler words from the same sentence only; if that is not enough, stop and report `Blocked` with the counts.
4. Report both values for document 05.

### Method
- Exact-string replacement; check with `uv run python tools/check_skill_size.py --headroom skills/plan-to-implementation-procedure/workflow.md`.

### Details
- Keep the rest of the paragraph (the `check_evidence_freshness.py` rules) untouched. Write the tool path and the statuses in backticks.

## Compatibility considerations
- Documentation only: the default mode of the tool is unchanged, so a reader who omits `--drift` still gets the printed lines.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `wc -c` before and after; `uv run python tools/check_skill_size.py`; `uv run python tools/check_skills_references.py`.

## Completion criteria
- `AC-7` of the Plan: Step 3a names `--drift` and the file is not larger.

## Out of Scope
- The baseline row (05), the tool (01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the Step 3a sentence and measure the size | Completed | 20261218-124426 | 20261218-124426 | Files: skills/plan-to-implementation-procedure/workflow.md; 30721 -> 30824 B |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-124426 | 20261218-124426 |  |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261217-195118_wfimp007_plan-evidence-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-115044_wfimp007_plan-evidence-drift.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-120858
- **Related target files**: `skills/plan-to-implementation-procedure/workflow.md`
