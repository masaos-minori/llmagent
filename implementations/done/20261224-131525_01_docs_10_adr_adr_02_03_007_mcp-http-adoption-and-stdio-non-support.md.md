## Goal
Replace the restatement in ADR-007 Decision Detail 10 by a pointer (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- Decision Detail 10 (line 79).

## Assumptions
- Read Decision Detail 10 and ADR-017 Decision Detail 2 first.

- ADR-017 Decision Detail 2 and INV-05 own the rule (read at plan time).

## Design decisions
- One paragraph edit.

## Alternatives considered
- Trimming Decision Detail 9: rejected in the Plan Design.

## Implementation
### Target file
`docs/10_adr/adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md`

### Procedure
- Keep the first sentence (each process reads its own configuration file; neither reads the other's file, ADR-002).
- Replace everything after it by: `Token supply, the `${ENV:MCP_<SERVER_KEY>_AUTH_TOKEN}` reference, and same-variable resolution are recorded in ADR-017 (`adr_02_03_017_mcp-authentication.md` Decision Detail 2 and INV-05).`

### Method
- Use Edit anchored on the sentence `Each file holds only a`; read the line first.

### Details
- Do not touch Decision Detail 9, INV-09, or Approval Record bullets.

## Compatibility considerations
- Documentation only; no Decision Detail wording, INV, or Approval Record bullet changes.

## Security considerations
N/A: documentation only; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_adr_reference.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- Decision Detail 10 has no `${ENV:` text and cites ADR-017 Decision Detail 2 and INV-05.

## Out of Scope
- Everything else in the document.

- Decision Detail 9, INV-09, ADR-017, and any ledger entry.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Applied; ADR checkers and gates pass |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | — | — | Applied; ADR checkers and gates pass |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-130737_adrnxt001_adr007-auth-single-source.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-131114_adrnxt001_adr007-auth-single-source.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-131525
- **Related target files**: `docs/10_adr/adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md`
