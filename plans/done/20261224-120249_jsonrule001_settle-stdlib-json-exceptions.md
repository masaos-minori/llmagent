## Goal
- Every remaining stdlib `json` import under `scripts/` is covered by a written exception.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- They include `mcp_servers/dispatch.py` and `shared/mcp_dedup_rows.py`, whose output is hashed or stored.
- No rule lists exceptions and no check detects a new use.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Refuted the count: 13 files import `json`, not 15; the other two matches were `jsonschema`.
- Parsing uses are not incidental: stdlib `json.loads` accepts `NaN` and large integers that `orjson` rejects, so converting them changes what a request may contain.

## Problem
A reader cannot tell a required canonical form from an oversight, and converting one could change stored hashes.

## Reason for Change
The rule and the code disagree.

## Implementation Intent
Convert the two uses whose bytes are only read by people or parsers, and list the other eleven with their reasons.

## Requirements
- `REQ-001`: `writer_main.py` and `recovery_drill.py` use `orjson`, with output that parses to the same values.
- `REQ-002`: `rules/coding.md` lists every other `json` import under `scripts/` with its reason.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/writer_main.py` | Modify: print the status reply with `orjson`. | Incidental use. | REQ-001; AC-1 | `print(json.dumps(reply)` (checked in Step 2) | `tests/audit_store/test_writer_main.py` | Verified |
| `scripts/db/recovery_drill.py` | Modify: write the artifact with `orjson` and `OPT_INDENT_2`. | Incidental use. | REQ-001; AC-1 | `json.dumps(artifact, indent=2)` (checked in Step 2) | `tests/db/test_recovery_drill.py` | Verified |
| `rules/coding.md` | Modify: add the exception list. | The rule has no exceptions. | REQ-002; AC-2 | `orjson` rule (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_tool_descriptions_sync.py` | N/A | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Existing writer_main and recovery_drill tests pass.
- `AC-2` (`REQ-002`): A search for `import json` returns exactly the listed files.

## Tests
- Existing tests and the import search.

## Documentation Impact
rules/coding.md.

## Assumptions
- The cited code is unchanged when implementation starts.
- The owner's `memo1.md` instruction of 2026-12-24 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/writer_main.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/db/recovery_drill.py` | Modify | Low | N/A | N/A | rsynced |
| `rules/coding.md` | Modify | Low | N/A | N/A | not applicable |

## Design
`writer_main.py` (status reply print) and `recovery_drill.py` (artifact file) move to `orjson`. `rules/coding.md` gains an exception list naming each remaining file and its reason: `agent/tool_preparation.py` (argument canonical form); `mcp_servers/dispatch.py` (idempotency key input); `mcp_servers/shell/shell_audit_details.py` (stored audit text); `shared/execution_snapshot.py` (hashed snapshot bytes); `shared/mcp_dedup_config.py` (hashed and compared form); `shared/mcp_dedup_ledger.py` (stored error record); `shared/mcp_dedup_rows.py` (stored and replayed results); `shared/security/posture_contract.py` (hashed contract form); `eventbus/config.py` (authorization baseline hash); `mcp_servers/server.py` (request parsing that accepts input orjson rejects); `eventbus/admin_route.py` (request parsing that accepts input orjson rejects). No hashed, stored, or parsed-input behavior changes.

## Implementation steps
1. **Phase 1: Apply the changes and verify**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002; `scripts/audit_store/writer_main.py`, `scripts/db/recovery_drill.py`, `rules/coding.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/audit_store/test_writer_main.py tests/db/test_recovery_drill.py` | pass | not run |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A consumer matches the printed text, not the JSON → **Mitigation**: No script under `deploy/` reads the status output.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the changes and verify | Completed | — | 20261224-130305 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-121603_01_scripts_audit_store_writer_main.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121603_02_scripts_db_recovery_drill.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121603_03_rules_coding.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-115033_jsonrule001_settle-stdlib-json-exceptions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-120249
- **Evidence revision**: e406d112519eaa305550344d5c048bd549967ead
- **Related target files**: `scripts/audit_store/writer_main.py`, `scripts/db/recovery_drill.py`, `rules/coding.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/audit_store/writer_main.py` | 1 | AC-1 | `tests/audit_store/test_writer_main.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/db/recovery_drill.py` | 1 | AC-1 | `tests/db/test_recovery_drill.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `rules/coding.md` | 1 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-121603 -->
