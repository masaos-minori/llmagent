## Goal

Correct the verification guide: broaden the 503 description to include posture, normalize the case-differing heading pair, add the Bearer header to authenticated route examples, and record the not-reproduced command-block claim (REQ-005, 503 and heading defects; REQ-006, Bearer header).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- UNK-01: if no command-example checker exists in the toolchain, AC-5 is recorded as lint plus internal-link checks only.

## Design decisions

- Record the malformed-command-block claim as not reproduced (all four fenced blocks are well-formed pairs); only the heading pair is normalized — no invented fix.

## Alternatives considered

- N/A: docs-only corrections.

## Implementation
### Target file
`docs/22_mcp/mcp_06_04_verification-methods.md`

### Procedure
- Broaden the 503 description at line 31 to include posture failures (matching line 26 and `mcp_02_02:126`).
- Normalize the heading pair `## Health Probes` (line 15) / `### Health probes` (line 17) to one consistent case.
- Add the required Bearer header to every authenticated route example, including the `/v1/tools` example at line 42.

### Method
- Keep tokens exported from the environment in the examples; never paste concrete token values.

### Details
- Add a short note recording that the issue's malformed-command-block claim was not reproduced.

## Compatibility considerations

- N/A: docs-only change.

## Security considerations

- N/A; examples must not contain real tokens.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/run_validation_gates.py`; no findings; every authenticated example carries the header (AC-4, AC-5).
- `uv run pytest tests/shared/test_security_posture_contract.py` confirms the 503 facts cited.

## Completion criteria

- 503 description includes posture, the heading pair is consistent, every authenticated example has the Bearer header, the not-reproduced note is recorded; checkers report no findings.

## Out of Scope

- The combined `22_mcp_all` document; any command-block "fix" for the not-reproduced claim.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-231953 | 20261203-232021 | Files: docs/22_mcp/mcp_06_04_verification-methods.md; 503 description broadened to include posture failures, heading pair normalized to title case, Bearer header added to the /v1/tools example; not-reproduced note: the issue's malformed-command-block claim was not reproduced - all four fenced command blocks are well-formed pairs (verified 2026-12-03); UNK-01: no command-example checker exists in the toolchain, so AC-5 is lint plus internal-link checks only |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261203-232021 | 20261203-232021 | run_validation_gates fast Pass; check_docs_consistency --domain mcp Pass; fact-check test 60 passed |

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
- **Requirement ID**: `REQ-005` (503 description and heading defect), `REQ-006` (Bearer header on authenticated examples)
- **Source issue**: `issues/20261130-093456_filemcp004_file-posture-config-docs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-161710_filemcp004_file-posture-config-docs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-222718
- **Related target files**: `docs/22_mcp/mcp_06_04_verification-methods.md`
