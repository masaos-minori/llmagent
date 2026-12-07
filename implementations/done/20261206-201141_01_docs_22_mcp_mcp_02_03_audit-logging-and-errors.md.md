# Implementation Procedure: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`

## Goal

Correct the Agent-side clause of the "Consumer inventory outcome" paragraph: remove the deleted memory-command module from the consumer list and state the rule through the single Agent-side append entry point, so the claim is verifiable without a hand-maintained file list. Documentation-only.

## Scope
**Release unit**: N/A: not part of a release unit

Documentation-only row (Path A scope), one paragraph clause in one file; the file is also a Modify target of open plan id `auditsql004`, so its landed edits must be preserved.

## Assumptions

- Overlap with plan id `auditsql004` is **compatible**: that plan's row for this document changes the record shape, the outcome vocabulary, and the no-auto-retry rule, and its procedure (`implementations/done/20261204-120758_21_docs_22_mcp_mcp_02_03_audit-logging-and-errors.md.md`) was executed on the Audit Log Format Note, not on the consumer paragraph. Re-read the file before editing and keep those edits.
- The reworded clause states the rule and points to `append_event()` in `scripts/agent/tool_audit.py`; it does not enumerate consumer files, because `config/documentation_canonical_sources.toml` has no audit entry, so the code entry point is the canonical source.
- The paragraph's first sentence ("Every writer in the consumer inventory reaches the store through the client") and the MCP-side sentences stay as written; only the Agent-side clause changes.
- Report-only, not edited: the archived plan row that named the memory-command module as a Modify target (`plans/done/20261203-092459_auditsql003_audit-emission-migration.md` row 194) is stale; archived plans are not checked for stale references. The cause recorded in the issue is corrected — the paragraph was introduced by the auditsql003 execution commit `80e35a511` (2026-12-06), after the module was already removed by `34e285b12` (2026-12-05).
- The memory-command path quoted in the paragraph is written here without backticks so the stale-reference checker does not read it as a live path reference; the paragraph itself must stop naming it.

## Design decisions

- Replace the enumerated Agent-side consumer list with a rule plus its pointer: every Agent-side writer appends through `append_event()` in `scripts/agent/tool_audit.py`, the single Agent-side append entry point, so the statement cannot go stale when a module is removed (`skills/DESIGN.md` "Avoid implementation-reference duplication", line 120).
- Keep the shared-counter statement, which names `count_and_report()` in `scripts/agent/tool_audit.py`.

## Alternatives considered

N/A: the plan requires a rule instead of a corrected file list; a corrected list keeps the same failure mode.

## Implementation
### Target file
`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`

### Procedure

1. Re-read the file before editing, because plan id `auditsql004` also modifies it, and keep any of its edits that has already landed.
2. Rewrite the Agent-side clause of the "Consumer inventory outcome" paragraph: drop the memory-command module, state the rule through `append_event()` in `scripts/agent/tool_audit.py`, and keep the shared-counter statement.

### Method

State the rule as one sentence — the Agent layer appends through `append_event()` in `scripts/agent/tool_audit.py`, the single append entry point — rather than listing consumer files. Keep the paragraph's other sentences, the audit contract, the outcome vocabulary, and the write policy unchanged. English.

### Details

- The clause currently names the memory-command module, which does not exist; the `--domain mcp` path-existence check reports it as the single stale reference in the file.
- The claim holds in current source: `append_event()` in `scripts/agent/tool_audit.py` is the only place in `scripts/agent/` that calls `client.append(event)`, and the Agent-side writers reach it through that entry point (`scripts/agent/audit_event_emitter.py`, `scripts/agent/tool_approval.py`, `scripts/agent/tool_result_audit.py`, `scripts/agent/commands/session_title.py`, `scripts/agent/repository_gateway.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/tool_run_recorder.py`). The current list names only five of them, which is why the clause becomes a rule.

## Compatibility considerations

Other MCP documents reference this paragraph; reference targets must stay valid. No contract, vocabulary, or write-policy change.

## Security considerations

N/A: documentation text only.

## Rollback considerations

N/A: revert the commit (single file, one clause).

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain mcp` — the warning for this file is gone; the warning for `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` remains (plan id `adrfu002`). Baseline at the current HEAD: 2 warnings.
- `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
- `uv run python tools/check_docs_quality.py`
- `uv run python tools/check_docs_content_policy.py`
- `uv run python tools/check_needs_confirmation_inventory.py`
- `git add -N` the changed file, then `uv run python tools/run_validation_gates.py`
- Coverage gate: N/A for the changed clause — Markdown prose adds no executable line; report the gate as executed.

## Completion criteria

- The document names no path that does not exist (REQ-001).
- The consumer clause states the rule through the single append entry point and agrees with the consumers found in current source (REQ-002).
- The audit contract, outcome vocabulary, and write policy are unchanged, and the edit is limited to the Agent-side clause (REQ-003).
- The `--domain mcp` warning for this file is gone and the docs checkers pass for it (REQ-004).
- The report-only findings are stated in the completion report and nothing outside the paragraph is edited (REQ-005).

## Out of Scope

- The audit contract, the outcome vocabulary, and the write policy in the document.
- Audit emission code and the consumer set itself.
- The other checker warning, which is plan id `adrfu002`.
- Every other document under `docs/`, including the archived plan row reported under REQ-005.
- The audit intent-before-dispatch work of plan id `auditsql004`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261207-090506 | 20261207-090533 | Agent-side clause rewritten; docs/22_mcp/mcp_02_03_audit-logging-and-errors.md only |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` and report the REQ-005 findings | Completed | 20261207-090533 | 20261207-090533 | N/A tests (docs-only); consistency (cmd_memory warning gone, 1 remaining is adrfu002), structure, quality, content_policy, needs_confirmation, run_validation_gates all Pass |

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
- **Requirement ID**: REQ-001 (no nonexistent path named) and REQ-002 (consumer statement matches current source)
- **Source issue**: `issues/20261206-115701_adrfu003_mcp-audit-stale-reference.md` (archived at `issues/done/` after the plan cycle)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-192143_adrfu003_mcp-audit-stale-reference.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261206-201141
- **Related target files**: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
