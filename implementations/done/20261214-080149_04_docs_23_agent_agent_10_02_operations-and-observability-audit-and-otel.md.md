## Goal
- Name the call identity in the fail-closed identity sentence of `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` by its contract field `request_id`, keep the logical-call-id wording the dedup store owns, and cite the record-shape owner at the rewritten passage (`REQ-007`: the sentence names `request_id`; `REQ-008`: cite the owner, do not restate the map).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-read the file immediately before editing: the sibling Plans doc002 and doc003 edit other passages of the same chapters (Plan Assumptions).
- Plan `UNK-01` (recommended, proceeded per memo2's owner-confirmation policy): the sentence lists the identifiers the record carries, so name `request_id`; keep the logical-call-id wording with its raw name `idempotency_key`, which `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` owns, and do not name the function parameter. The owner of the Agent chapter confirms during procedure review.
- Baseline measured 2026-12-14: line 85 holds this file's only `mcp_request_id` occurrence; `source` and `idempotency_key` in the same sentence are live names and stay.

## Design decisions
- Rewrite the two identity parentheticals in the one sentence (line 85) and add one owner citation for the record shape; the sentence's fail-closed behavior, `audit_tool_exec`, `AuditUnavailableError`, and the workflow-context clause stay as they are (Plan row: "Name the call identity in the fail-closed sentence by its contract name").
- Cite by relative link in the form the document already uses, which links the `mcp_06_05` runbook as `../22_mcp/mcp_06_05_reading-audit-logs.md` in the same section: `[mcp_02_03](../22_mcp/mcp_02_03_audit-logging-and-errors.md)` for the record shape, `[db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md)` for the raw key's owner.

## Alternatives considered
N/A: the Plan fixes the wording through `UNK-01`; the rejected alternative (naming the runtime parameter instead of the stored field) is what the Plan's recommended answer avoids, because the sentence lists record identifiers and `skills/DESIGN.md` forbids implementation-location mapping in `docs/*.md`.

## Implementation
### Target file
`docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`

### Procedure
- In the `### Mandatory and Best-Effort Records` list, rewrite the identity clause of the Mandatory bullet (line 85).

### Method
- One Edit of one sentence. Recommended text for the clause:

  When the client cannot reach the Writer, the call identity (`request_id` or `source`), the logical
  call id (the raw `idempotency_key` the dedup store keys on:
  [db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md)), or the workflow context is missing,
  `audit_tool_exec` raises `AuditUnavailableError`, and the caller treats the call as denied
  (fail-closed; record shape: [mcp_02_03](../22_mcp/mcp_02_03_audit-logging-and-errors.md)).

### Details
- Anchor (line 85, measured 2026-12-14): "the call identity (`mcp_request_id` or `source`), the logical call id (`idempotency_key`), or the workflow context is missing".
- Keep one line per sentence only where the bullet already wraps; do not re-flow the two bullets below it (Best-effort and the approved-exception bullet).
- Do not add a `Needs confirmation` marker: the Plan records `UNK-01` as non-blocking and the owner confirms at procedure review.
- Verification results for this cycle, measured before the edit at head 17ffba811. Line 85 read as recorded in the Anchor, and the two bullets below it were single long lines, so the recommended clause was applied as one line rather than the wrapped form shown in Method, which is the file style.
- Verification results after the edit. Line 85 names the contract field, keeps the source name and the logical-call-id wording attributed to the dedup-store owner, and cites the record shape owner at the same passage. The search over the file reports no retired-name hit, the map-copy pattern search over the MCP chapter reports no hit, and both relative links resolve to existing files.

## Compatibility considerations
- The wording must stay consistent with the fail-closed behavior the same document states elsewhere (the bullet's `AuditUnavailableError` clause) and with `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`; neither is edited by this Plan (`AC-9` restricts the diff to the four doc001 targets).

## Security considerations
N/A: documentation-only wording change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n "mcp_request_id" docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` — no hit; the sentence names `request_id` (AC-1, Validation plan row 4).
- `rg -n "\`event\`.*\`event_type\`|\`ts\`.*\`occurred_at\`|\`task_linkage\`.*\`task_id\`" docs/22_mcp/` — no hit (AC-7, no map copy; the rewritten sentence cites the owners rather than restating rows).
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain agent`, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/run_validation_gates.py` — all exit 0 (AC-8).
- `git diff --stat` lists only the four doc001 target documents (AC-9).

## Completion criteria
- The Mandatory bullet names `request_id`, keeps `source` and the logical-call-id wording with its raw name attributed to `db_09`, cites `mcp_02_03` for the record shape at the same passage, and the file contains no `mcp_request_id` occurrence.

## Out of Scope
- The Best-effort bullet and the approved-exception bullet, the OTel passages, and every other passage of the file; `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` and `docs/41_db/db_10_audit_store.md` (owners, not edited); `mcp_04_01` audit-layer wording (doc002) and EventBus audit wording (doc003).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the fail-closed identity clause per Procedure/Method/Details | Completed | 20261214-144200 | 20261214-144200 | one sentence, line 85 The identity clause at line 85 names the contract field and cites the record-shape and dedup-store owners. The sentence was applied on one line to match the bullet style of the file. |
| 2 | Run the searches and documentation gates in the Validation plan | Completed | 20261214-144200 | 20261214-144200 | docs-only row: no test changes (the Plan adds none) Searches show no retired name in the file and no map copy in the MCP chapter. Content policy, docs quality, agent domain consistency, reference table, and validation gates all exit 0, and both relative links resolve to existing files. |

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
- **Requirement ID**: `REQ-007` (fail-closed sentence names `request_id`), `REQ-008` (cite the owner, no map copy)
- **Source issue**: `issues/done/20261213-134833_doc001_mcp-request-id-normalized.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-213506_doc001_mcp-request-id-normalized.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-080149
- **Related target files**: `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`
