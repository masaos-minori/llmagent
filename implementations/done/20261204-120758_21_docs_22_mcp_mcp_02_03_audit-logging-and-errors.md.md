## Goal

Record the intent and completion flow, the vocabulary, and the no-auto-retry rule in the audit doc.

## Scope
**Release unit**: F documentation

Phase 7 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 21): Modify: record the intent and completion phases as one operation, the outcome vocabulary, and the no-auto-retry rule.

## Assumptions

- `docs/00_index.md` MCP server spec row maps the audit doc; lines 22-28 name the three layers and line 60 records a per-server decision that this Plan does not amend (Plan `auditsql003` records the supersession for a consumer).
- Correction (re-measured 2026-12-06, HEAD `7df285b9c3aa`): the doc no longer has a three-layer table. Lines 22-29 are the "Audit Log Format" authority table (entry point, record shape, vocabularies, detail keys, destination), which is the store model Plan `auditsql003` row 57 owns; that rewrite is already in place. Line 60 is blank. The per-consumer failure policies, including the per-server decisions this row must not amend, are at line 71, and the quoted outcome value this row changes is at line 127, not line 118.
- Shared row with Plan `auditsql003`, whose row 57 rewrites the three-layer table as the store model; the intent and completion phase wording, the vocabulary, and the no-auto-retry rule belong here.
- Correction (verified 2026-12-06): the intent record is written today on the Agent tool-call path, so the issue's claim that no code writes the intent event is stale for this path. `scripts/agent/tool_result_audit.py::record_tool_intent` appends the intent record through the client with `outcome` `allowed`, and `record_tool_exec` appends the completion record; the two records of one operation join on `idempotency_key_hash` and `args_hash` and are told apart by `outcome`, because `phase` is an `mcp_tool_exec` detail key and not a `tool_exec` one (owner decision of 2026-12-06). The doc's Note names only the File delete path, so this row adds the Agent-side pair and names the two phases as one operation.
- Correction (verified 2026-12-06): the no-auto-retry rule is already recorded, at line 73 and line 121 with the outcome table at lines 123-127, and the plan changes no membership in `NO_AUTO_RETRY_OUTCOMES`. The remaining change in this row is the quoted spelling at line 127 and the phase framing at line 61.
- Correction (verified 2026-12-06): `docs/41_db/db_04_audit-tables-and-retention.md` does not exist. The audit-store write owner is recorded in `docs/41_db/db_10_audit_store.md` through ADR-018. The audit doc makes no claim about a process opening the store in write mode, so there is nothing to remove for the DB decision; the two-store contract row is Plan row 28.

## Design decisions

- The doc owns the audit record shape and the per-consumer failure policies, so the decided values are recorded here.

## Alternatives considered

N/A: the doc states the values the plan decided on 2026-12-04; leaving the hyphenated quote would document a superseded spelling.

## Implementation
### Target file
`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`

### Procedure
Record the intent and completion phases as one operation, the decided spelling, and the extended no-auto-retry rule.

### Method
Write the decided value as quoted text, "confirmed_not_applied"; keep the per-server decision note intact.

### Details
Lightweight docs row.



## Compatibility considerations

Other MCP docs reference this section; reference targets must stay valid.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` after `git add -N` for new docs.
- `uv run pytest tests/docs/test_db_ownership_boundaries.py -q`.

## Completion criteria

The doc states the two phases, the decided vocabulary, and the no-auto-retry rule.

## Out of Scope

The three-layer table rewrite owned by Plan `auditsql003` row 57.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-181100 | 20261206-181100 | Documentation-only cycle. Changed file: docs/22_mcp/mcp_02_03_audit-logging-and-errors.md. Phase framing added to the Audit Log Format Note and the quoted outcome value rewritten to the decided spelling. |
| 2 | Update the documentation text per Procedure | Completed | 20261206-181100 | 20261206-181100 | Documentation text updated per Procedure: the two phases recorded as one operation, the decided spelling, the no-auto-retry rule left as recorded (already stated). |
| 3 | Run the docs gate (`uv run python tools/run_validation_gates.py`) | Completed | 20261206-181100 | 20261206-181100 | Docs gates pass (run_validation_gates.py fast mode); tests/docs/test_db_ownership_boundaries.py 6/6 pass. Full suite deferred to the single end-of-batch run for unit F. |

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
- **Requirement ID**: REQ-001, REQ-005, REQ-012; AC-8
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
