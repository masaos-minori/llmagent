## Goal

Remove the `ActionResult` name from the grouping row at
`docs/40_shared/shared_02_01_types_and_protocols-core-types.md:32`, so the core-types inventory no
longer groups a deleted phantom type under live-consumer vocabulary (mcpsrvrev008 REQ-003).

## Scope
**Release unit**: module + test + two baseline rows + two docs edits

Commit together with the other five Scope paths of this Plan (Plan `## Release units`): the row
names the deleted module's type, and the grouping row is accurate only after the deletion lands in
the same commit (Plan Design decision 4).

- In scope (this document): the single name `ActionResult` in the grouping row at `:32` of
  `shared_02_01`, and nothing else in the file.
- Out of this document: the module and test deletions (documents seq 01-02), the two baseline row
  removals (seq 03-04), and the `shared_02_02` section-7 deletion (document seq 05).

## Assumptions

- The row is verbatim at HEAD `632771286` (reverified in Step 3a of this conversion): `:32` reads
  "- Agent action and tool metadata: `ActionResult`, `ToolSpec`, `ToolCallResult`/`TransportErrorInfo`,
  `ToolDefinition`." — after the edit it must read "- Agent action and tool metadata: `ToolSpec`,
  `ToolCallResult`/`TransportErrorInfo`, `ToolDefinition`." (Plan Goal, AC-3).
- The other three names in the row are live types with real consumers (`shared/tool_spec.py` and
  the `shared_02_02` cohabitants); only `ActionResult` is deleted vocabulary (Plan Background).
- `rg -ln "ActionResult" docs` names `agent_14` (the `Conversation*` pair, stays) plus the two
  `docs/40_shared/` documents; after documents seq 05-06 the sweep is clean (Plan Background).

## Design decisions

- Name deletion, not row deletion: the grouping row stays with its three live names; only the
  `ActionResult`, entry (name plus following comma-space) is removed (REQ-003, AC-3 exact wording).

## Alternatives considered

- Replacing `ActionResult` with `ConversationActionResult` in the row: rejected — `shared_02_01`
  inventories `shared/` types; the agent-owned pair is inventoried in `agent_14` and named by
  neighboring rows, and relocation is forbidden (REQ-001; UNK-02 disposition).

## Implementation
### Target file
`docs/40_shared/shared_02_01_types_and_protocols-core-types.md`
### Procedure
1. In the grouping row at `:32`, delete exactly "`ActionResult`, " (the backticked name plus its
   comma and space) so the row reads "Agent action and tool metadata: `ToolSpec`,
   `ToolCallResult`/`TransportErrorInfo`, `ToolDefinition`."
2. Change nothing else in the file. Run the docs gates on the edited document.
### Method
Single-token deletion inside one existing bullet line; no structural change (the file's heading and
list layout stay, per `check_docs_structure.py`).
### Details

- After the edit the file contains no `ActionResult` mention; the remaining grouping rows (core
  types with real consumers) are byte-identical (REQ-004 diff-scope proof: `git diff` shows a
  one-line change for this file).

## Compatibility considerations

- Docs only: no runtime, config, or API contract change; `docs/` is rsynced by `deploy/deploy.sh`
  `:212`, so the edited document propagates on the next deploy (Plan Background).
- No generated-table or manifest row references this grouping line; `generate_reference_table.py
  --check` must still be green (Plan Documentation Impact).

## Security considerations

- N/A: documentation accuracy fix; no security behavior described differently.

## Rollback considerations

- N/A: revert the single 008 commit; a partial revert (type deleted, name kept) leaves the
  inventory naming a non-existent type by design (Plan Release units).

## Validation plan

- Scoped, after all six release-unit edits are in the working tree: `rg -n "ActionResult" docs/40_shared/shared_02_01_types_and_protocols-core-types.md`
  empty; `:32` matches the AC-3 wording verbatim (AC-3).
- Batch gates at end of the release unit (run once for the unit): `uv run python
  tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python
  tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain
  agent`, `uv run python tools/generate_reference_table.py --check`, plus the full marker-filtered
  suite and `uv run python tools/run_validation_gates.py --full`.

## Completion criteria

- `shared_02_01:32` reads "Agent action and tool metadata: `ToolSpec`,
  `ToolCallResult`/`TransportErrorInfo`, `ToolDefinition`." and the file contains no `ActionResult`
  (AC-3).
- `git diff` on this file shows exactly the one-line change (AC-4 diff scope: the commit touches
  exactly the six Scope paths).
- The docs gates pass on the edited document.

## Out of Scope

- The sibling Scope files (module, test, two baselines, `shared_02_02` — documents seq 01-05).
- Every other line of `shared_02_01`, including the neighboring grouping rows that name live types.
- `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (names only the `Conversation*`
  pair; stays byte-identical) and every other docs file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-180511 | 20261217-180511 | Removed the name ActionResult, from the grouping row at shared_02_01:32; row now names ToolSpec, ToolCallResult/TransportErrorInfo, ToolDefinition (AC-3 wording) |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no new tests (Plan Tests section); the docs gates are the validators |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-180511 | 20261217-180511 | Scoped validation 2026-12-17: rg ActionResult in the document empty, one-line diff; docs gates inside gates --full all Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: the docs edit IS this row's implementation (Plan row 6) |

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
- **Requirement ID**: REQ-003, REQ-005
- **Source issue**: issues/20261214-174008_mcpsrvrev008_delete-unwired-action-result.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-080758_mcpsrvrev008_delete-unwired-action-result.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-171516
- **Related target files**: `docs/40_shared/shared_02_01_types_and_protocols-core-types.md`
