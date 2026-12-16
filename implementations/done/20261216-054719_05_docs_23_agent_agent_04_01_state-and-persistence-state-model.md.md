## Goal

- Record the one-target rule in the state-model doc: extend the `:40` sentence so that one captured target governs every write of a title flow - the LLM write and the fallback write are checked against the same target (REQ-008).

## Scope

**Release unit**: doc sentence and gates

## Assumptions

- Verified at HEAD 146f02001: `:40` carries the generation/target sentence ("the target captured when it was created"); `### Session Title Generation Fallback Logic` is `:72-82` with the table at `:76-80` and the audit paragraph at `:82` (where `sessrev010` adds its prompt-cap sentence). `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md:60` is only a `/session rename` row - the Issue's doc pointer is a factual error and that file stays untouched (AC-6).
- Re-verified at execution time 2026-12-16 (HEAD 6c4f1c7e2): the `:40` sentence byte-identical; `### Session Title Generation Fallback Logic` `:72` with the table `:76-80` and the audit paragraph `:82` - that paragraph now ends with the `sessrev010` prompt-cap sentence (one merged paragraph, wording non-conflicting with this extension). `agent_07_07:60` still only the `/session rename` row. `agent_13_reference-api-generated.md` and `agent_api.yaml` carry no `SessionTitleService` row (UNK-01 probe: the generated tables record module-level names only; the `--check` gate run confirms).
- Commit order is the Plan's Implementation steps and Release unit 1: commit 1 (phase 2) adds the failing mid-await services test, commit 2 (phase 3) is the contract (service signature, imports, both docstrings, the `:91` call site), commit 3 (phase 4) updates the 13 service call sites; the three commits revert bottom-up and phases 2-4 form one release unit that must move together for the tree and the suite to be green.
- Verified at HEAD 146f02001: the service reads the target at `scripts/agent/services/session_title.py:38` and writes at `:39`; the sole production call site is `scripts/agent/commands/session_title.py:91`; the three dependency Plans are archived as plans/done/20261215-180605_sessrev013_build-session-test-schemas.md, plans/done/20261215-181516_sessrev009_recheck-stale-lazy-imports.md and plans/done/20261215-182134_sessrev010_name-title-truncation-caps.md (procedure passes 20261216-044110, 20261216-051735, 20261216-053236).

## Design decisions

- Extend the existing `:40` sentence in place - no new paragraph, no tables, no signature listings (REQ-008); the wording describes the landed flow, so this commit lands after the contract unit.

## Alternatives considered

- Edit `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` as the Issue instructed: rejected - verification located the title flow in `agent_04_01` (AC-6 finding).
- Add a dedicated title-flow paragraph: rejected - REQ-008 caps the change to one sentence extension.

## Implementation

### Target file
`docs/23_agent/agent_04_01_state-and-persistence-state-model.md`

### Procedure

1. In commit 5 (Plan Phase 6): extend the `:40` sentence with the same-target-governs-both-writes clause; confirm the `:76-80` table and the `:82` paragraph (including the `sessrev010` sentence) are absent from the diff.
2. Run `uv run python tools/check_docs_quality.py`.

### Method

- One sentence extension; no structural doc changes.

### Details

- `UNK-01`: the gate step runs `tools/generate_reference_table.py --check`; regenerate only if it reports drift from the service signature change and report which row changed.

## Compatibility considerations

- The `sessrev010` sentence nearby and this extension describe the same flow; the Plan Assumptions record them as non-conflicting sections.

## Security considerations

- Documentation only.

## Rollback considerations

- Commit 5 reverts alone (Release unit 3).

## Validation plan

- `git diff -- docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` and the fallback-table region: empty (AC-6).
- `uv run python tools/check_docs_quality.py`: green (AC-6).

## Completion criteria

- The doc names the one-target-per-title-flow rule next to the target-capture sentence, the table and the other chapter stay untouched (REQ-008; AC-6).

## Out of Scope

- `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`, the fallback table rows, new pages or tables, and the generated API indexes beyond the UNK-01 check outcome.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend the agent_04_01 target sentence with the one-target rule | Completed | — | 2026-12-16 | REQ-008; commit f0aa7943c; Plan step 6 |
| 2 | Run the docs gate and confirm the agent_07_07 and fallback-table no-edit findings | Completed | — | 2026-12-16 | AC-6; docs gates clean; UNK-01 manifest row regenerated in 84224b116 |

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
- **Requirement ID**: REQ-008
- **Source issue**: issues/20261214-112929_sessrev011_own-title-target-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-182641_sessrev011_own-title-target-once.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-054719
- **Related target files**: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 6c4f1c7e2: `:40` sentence byte-identical; the fallback section confirmed at `:72` with the `sessrev010` sentence merged into the `:82` paragraph; `agent_07_07:60` confirmed as only the `/session rename` row (AC-6 no-edit finding); UNK-01 probe found no `SessionTitleService` method rows in the generated tables (annotation bullet).
- Executed in commit f0aa7943c: the `:40` sentence extended in place - one captured target governs every write of a title flow, the generated write and the fallback write both checked against the same value; no tables, no signature listings, one replaced sentence line in the diff.
- Gates in the commit: `agent_07_07` and the `:76-82` region absent from the doc diff; `check_docs_quality.py` and `check_docs_consistency.py --domain agent` clean. UNK-01 outcome from the gate step: `generate_reference_table.py --check` reported manifest drift on the `agent_api.yaml` `SessionTitleService` class row (it records the class docstring summary, not method signatures) - regenerated in commit 84224b116 (one manifest line plus the mirrored `agent_14` table row); `--check` then reports no drift.
