## Goal
- Modify: write the artifact with `orjson` and `OPT_INDENT_2`.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/db/recovery_drill.py`.

## Assumptions
- `json.dumps(artifact, indent=2)` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/db/recovery_drill.py`
### Procedure
- Modify: write the artifact with `orjson` and `OPT_INDENT_2`.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `writer_main.py` and `recovery_drill.py` use `orjson`, with output that parses to the same values.
- Design (from the Plan): `writer_main.py` (status reply print) and `recovery_drill.py` (artifact file) move to `orjson`. `rules/coding.md` gains an exception list naming each remaining file and its reason: `agent/tool_preparation.py` (argument canonical form); `mcp_servers/dispatch.py` (idempotency key input); `mcp_servers/shell/shell_audit_details.py` (stored audit text); `shared/execution_snapshot.py` (hashed snapshot bytes); `shared/mcp_dedup_config.py` (hashed and compared form); `shared/mcp_dedup_ledger.py` (stored error record); `shared/mcp_dedup_rows.py` (stored and replayed results); `shared/security/posture_contract.py` (hashed contract form); `eventbus/config.py` (authorization baseline hash); `mcp_servers/server.py` (request parsing that accepts input orjson rejects); `eventbus/admin_route.py` (request parsing that accepts input orjson rejects). No hashed, stored, or parsed-input behavior changes.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- Existing writer_main and recovery_drill tests pass.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-125951 | 20261224-125951 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-125951 | 20261224-125951 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-125951 | 20261224-125951 |  |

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
- **Source issue**: issues/20261224-115033_jsonrule001_settle-stdlib-json-exceptions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-120249_jsonrule001_settle-stdlib-json-exceptions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-121603
- **Related target files**: `scripts/db/recovery_drill.py`
