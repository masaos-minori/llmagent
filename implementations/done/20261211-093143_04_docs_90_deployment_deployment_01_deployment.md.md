## Goal
Replace the all-or-nothing claim in the binary section of the guide with the real guarantee and the recovery step (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the "Build, freshness, and rollback" paragraph (line 267), the clause "and their swap and rollback are all-or-nothing".
- Out of scope: the LLM gate paragraph (line 159, another Plan) and every other sentence of the paragraph.

## Assumptions
- Compatible overlap with the llmgate001 Plan: different paragraph; re-read the file before editing.
- The sentence "so a failed build leaves the previous binaries untouched" stays true (a failed build never reaches the swap).

## Design decisions
- Operator-boundary wording only: per-file atomic replacement, restore on a failed swap, a reported possibly mixed set with the previous set in `/opt/llm/bin.prev/`, and `bash deploy/build_binaries.sh --rollback` as the recovery step.

## Alternatives considered
N/A: documentation wording; the Plan fixed the content.

## Implementation
### Target file
`docs/90_deployment/deployment_01_deployment.md`

### Procedure
1. Replace ", and their swap and rollback are all-or-nothing" with a clause stating: each binary file is replaced atomically, a failed swap restores the previous set, and if that restore also fails the tool reports that the set may be mixed and keeps the previous set in `/opt/llm/bin.prev/`, from which `bash deploy/build_binaries.sh --rollback` restores it; the set as a whole is not swapped atomically.
2. Keep the rest of the paragraph unchanged.

### Method
- Edit in place; keep the paragraph as one paragraph.

### Details
- No heading, table, or link changes.

## Compatibility considerations
N/A: documentation wording; the failure-report behavior comes from seq 02.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (and `--full` before closing the Plan) passes.

## Completion criteria
- The guide states the per-file guarantee, the restore on failure, the possible mixed set, and the recovery step, and contains no whole-set atomicity claim (`REQ-005`).

## Out of Scope
- Other paragraphs of the guide.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the paragraph clause | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
| 2 | Run the documentation gates | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261210-095630_binswap001_binary-swap-atomicity-claim.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-091158_binswap001_binary-swap-atomicity-claim.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093143
- **Related target files**: `docs/90_deployment/deployment_01_deployment.md`
