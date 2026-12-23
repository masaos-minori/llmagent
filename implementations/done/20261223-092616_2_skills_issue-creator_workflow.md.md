## Goal
- `skills/issue-creator/workflow.md` Step 9a states the same rule as `templates/issue.md` (REQ-001), adding no bytes to the file.

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: a net-zero text replacement inside `### Step 9a: Evidence and assumptions`.
- Out of scope: other Steps, `templates/issue.md` (its own document), a checker.

## Assumptions
- The file is 22831 B, equal to its ceiling (Plan Step 3 check), so the edit must not increase the byte count; verify with `wc -c` before and after.
- Step 9a today has one sentence for code review / investigation evidence, a three-bullet block for user-request-only issues, and a `Completed when` line. Only the first sentence is rewritten.
- Evidence freshness: `tools/check_evidence_freshness.py check` exited 0 on 2026-12-23.

## Design decisions
- Replace the first paragraph of Step 9a (the Evidence labels sentence) with a shorter paragraph that keeps its meaning and adds the rule; the bytes saved pay for the rule.
- The three-bullet block and the `Completed when` line stay untouched, so no existing rule is dropped.

## Alternatives considered
N/A: adding a new Step or bullet would exceed the byte ceiling.

## Implementation
### Target file
`skills/issue-creator/workflow.md`

### Procedure
1. Record `wc -c skills/issue-creator/workflow.md` (expected 22831).
2. Replace the first paragraph of `### Step 9a: Evidence and assumptions` as below.
3. Re-run `wc -c`: the result must be 22831 or less. If it is larger, shorten the new text, not other Steps.
4. Compare the Step 9a diff sentence by sentence: the Evidence labels / Confidence levels reference and the "no parallel scheme" prohibition must both survive (Plan Risk).

### Method
Exact text replacement (`Edit`) of the paragraph; the old text is unique in the file.

### Details
Old text:

```text
When the issue is based on code review or investigation, apply `skills/DESIGN.md` Evidence
labels and Confidence levels — MUST NOT invent a parallel confirmed/assumption/unknown scheme.
```

New text (draft; trim wording until the byte count is not above the old text, 193 B including the newline):

```text
For code review or investigation, use `skills/DESIGN.md` Evidence labels and Confidence
levels, no parallel scheme. A completeness, count, or line-reference claim cites its command.
```

The exact bytes are measured at implementation time with `wc -c`; the draft is a starting point, not a frozen string.

## Compatibility considerations
N/A: instruction text only; headings and Step numbering are unchanged.

## Security considerations
N/A: instruction text, no secrets, no runtime behavior.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `wc -c skills/issue-creator/workflow.md` is at most 22831.
- `uv run python tools/run_validation_gates.py`: no Fail (the gate selects the skill-size and structure checkers for a `skills/` file).

## Completion criteria
- `AC-1` (`REQ-001`): Step 9a states the rule.
- File size does not exceed 22831 B; the gates report no Fail.

## Out of Scope
- `templates/issue.md` (row 1).
- A checker that enforces the rule.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Net-zero bytes |
| 2 | Run the validation gates (`tools/run_validation_gates.py`) | Completed | — | — | Docs-only row: no test step |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261222-225616_wfflow006_record-issue-evidence-commands.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-231232_wfflow006_record-issue-evidence-commands.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-092616
- **Related target files**: `skills/issue-creator/workflow.md`
