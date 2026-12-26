# Bound the context size of a batch run

## Priority
Medium

## Summary
A batch run stays in one session until the list ends. Add a boundary so that a batch does not carry the context of all earlier batches.

## Background
- `Operationally observed`, from a one-off scan of the Claude Code session transcripts of this host for 2026-12-20 to 2026-12-26 (approximate pattern counts, not reproducible from the repository): sessions were compacted 29 times, and the context sent per API call averaged about 200 thousand tokens.
- `Explicit in code`: `skills/batch-review/workflow.md` has a progress file that a later session resumes from, and a stop rule based on Issue priority. It names no boundary based on context size.
- `issues/done/20261226-074453_batchskill001_skill-for-batch-runs.md` created the skill after most of the measured runs, so its effect on context size is not measured yet.

## Problem
Long sessions resend a large context on every call and lose detail at each compaction.

## Reason for Change
Batch runs are the normal way of working on this repository, so the cost recurs.

## Implementation Intent
Measure one run that uses `batch-review` first. If context still grows across batches, run each batch in a separate agent or end the session after a stated number of batches, resuming from the progress file.

## Target Files or Areas
- `skills/batch-review/workflow.md`

## Required Changes
- Measure the context size across one `batch-review` run.
- State the batch boundary if the measurement shows growth.

## Constraints
- Batches stay sequential.
- Delegation to another agent needs the permission the client requires for it.

## Acceptance Criteria
- The measurement is recorded.
- The workflow states the boundary, or records why none is needed.

## Testing Expectations
Run `uv run python tools/run_validation_gates.py`, which covers the skill reference, skill size, and document checks for the changed files.

## Documentation Impact
No `docs/` change. The changed rule or skill text is the documentation.

## Out of Scope
- Changing the stages or the stop rule.

## Dependencies
N/A: none

## Unresolved Questions
- 不明: whether the owner prefers separate sessions or separate agents.

## AI Implementation Instruction
Do not add the boundary before the measurement.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-160516
- **Related target files**: `skills/batch-review/workflow.md`
