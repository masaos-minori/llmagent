# Delete or record the reviewed turn-runtime public members that no production code calls

## Priority
Low

## Summary
Several public members of the reviewed REPL turn-runtime modules are kept alive only by tests and the generated API inventory: `HistoryManager.count_tokens_async`, `HistorySelectionPolicy.ordered_reduction_candidates`, `HistoryManager.snapshot_config`/`restore_config`, the `CliOutputPort` progress write/clear pair, `message_schema.is_trusted_source`/`get_allowed_ephemeral_keys`, and the `AgentSession` title-pending surface (`is_title_pending`, `set_title_pending`, `_title_pending_ids`). Each must be deleted or recorded as an intentional contract with its owner.

## Background
Call-site scans (`rg` over `scripts/`) confirm: `count_tokens_async` is called only from `tests/agent/test_history_manager.py`; `ordered_reduction_candidates` has no caller at all (its own module docstring promises a "caller that applies the" order, but no caller exists); `snapshot_config`/`restore_config` have zero matches outside their definitions; `CliOutputPort.write_progress`/`clear_progress` are reachable only through `CLIView` forwarders whose own production callers were not confirmed; `is_trusted_source`/`get_allowed_ephemeral_keys` match only `tests/agent/test_ephemeral_filtering_security.py`. The session pass added the `AgentSession` trio: `set_title_pending(True)` is called only from `tests/agent/test_agent_session.py`, `is_title_pending` has no `scripts/` call site (only mocked), and `set_title` internally calls `set_title_pending(False)`, so `_title_pending_ids` never gains an entry in production. The generated inventory (`docs/23_agent/agent_13_reference-api-generated.md`) and `tools/scan_import_graph.py` edges make these look live.

## Problem
Each retained-but-uncalled member is a contract maintainers must honor while no production failure path can report it, and ADR-019 fan-in readings plus the API inventory overstate live coupling built on them. The ephemeral-key pair is the most sensitive: if enforcement is genuinely unwired, the security test proves only the helper, not the enforcement.

## Reason for Change
The repository already settled this decision style for the dead `LatencySnapshot` surface in `implementations/20261220-213855_*`: delete the surface or record it as an intentional contract with a named owner. The reviewed modules carry the same shape.

## Implementation Intent
Per item, choose one: delete the member (and its test if the test only proves the helper), wire the intended caller if one was clearly meant to exist, or record an intentional-contract note (e.g. "public API kept for X") in the module docstring. The `is_trusted_source`/`get_allowed_ephemeral_keys` pair needs an enforcement-trace step first: determine where ephemeral-key filtering actually runs in production.

## Target Files or Areas
- `scripts/agent/history.py`
- `scripts/agent/history_selection_policy.py`
- `scripts/agent/output_port.py` and `scripts/agent/cli_view.py`
- `scripts/agent/message_schema.py`
- `scripts/agent/session.py` (title-pending surface)
- the matching test modules under `tests/agent/`

## Required Changes
- A recorded decision per member (delete / wire / intentional contract).
- Enforcement trace for the ephemeral-key helpers before any deletion.
- API inventory regeneration after deletions.

## Constraints
- No behavior change to live paths: deletions limited to members with confirmed zero production callers at implementation time (re-verify with `rg`, the inventory may lag).
- Test deletions only where the test's sole subject is the removed member.
- If the enforcement trace shows the ephemeral helpers are the production enforcement point invoked via an indirect route, wire or document that route instead of deleting.

## Acceptance Criteria
- Every listed member is either absent from source or carries a named intentional-contract record.
- `docs/23_agent/agent_13_reference-api-generated.md` regenerated with no stale entries.
- Targeted tests pass after the deletions/records.

## Testing Expectations
Targeted pytest on `tests/agent/test_history_manager.py`, `tests/agent/test_ephemeral_filtering_security.py`, and the output-port tests; no full-suite run.

## Documentation Impact
Regenerate the API inventory; no new documentation content beyond intentional-contract notes in module docstrings.

## Out of Scope
Test-side consolidation (duplicate test class names across modules) — tracked separately as an unadjudicated review observation, not this issue.

## Dependencies
- `implementations/20261220-213855_*` (precedent) — the recorded decision style this issue follows.
- `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` — the fan-in evidence these members distort.

## Unresolved Questions
- Whether `tool_override` on `ConversationStateManager`/`WorkflowEngineAdapter` is exercised indirectly by a command-path test or genuinely uncovered (`Needs confirmation` before adding it to the member list).

## AI Implementation Instruction
One member (or member pair) per change-step with its decision recorded in the commit message. Do the ephemeral-helper enforcement trace before touching `message_schema.py`.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-010544
- **Related target files**: `scripts/agent/history.py`, `scripts/agent/history_selection_policy.py`, `scripts/agent/output_port.py`, `scripts/agent/cli_view.py`, `scripts/agent/message_schema.py`, `scripts/agent/session.py`
