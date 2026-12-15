## Goal

- Record the prompt-input cap in the doc that actually describes the title flow: one sentence in `### Session Title Generation Fallback Logic` stating the cap and its service ownership, without quoting the numeric value (REQ-006).

## Scope

**Release unit**: doc sentence and gates

## Assumptions

- Verified at HEAD 146f02001: the section heading is at `:72`, the fallback table and paragraphs at `:74-82`; `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md:60` is only a `/session rename` row - it has no title-generation description, so the Issue's pointer there was a factual error and that file stays untouched (AC-4 finding).
- `docs/23_agent/agent_03_01_turn-processing-flow-overview.md:88` mentions the title generation task and needs no change.
- Commit order (Plan Implementation steps): commit 1 (phase 2) is the constant plus slice switch, commit 2 (phase 3) the pin test, commit 3 (phase 4) the doc sentence; each revert removes exactly one concern.

## Design decisions

- One sentence placed in the paragraph after the fallback table: the prompt input sent to the LLM is capped by a fixed bound owned by the session title service, and the cap limits only what the model sees, not the stored or displayed title (REQ-006).
- No numeric value is quoted (the Issue's "without quoting the numeric value as a deployed default") and no table is added.

## Alternatives considered

- Editing `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` as the Issue instructed: rejected - verification located the title flow in `agent_04_01`; editing agent_07 would add a description the chapter's scope does not carry (AC-4 finding).
- Quoting `200` in the sentence: rejected - REQ-006 forbids it; the pin test owns the value.

## Implementation

### Target file
`docs/23_agent/agent_04_01_state-and-persistence-state-model.md`

### Procedure

1. In commit 3 (Plan Phase 4): append the sentence to the paragraph following the fallback table (`:82` region) in `### Session Title Generation Fallback Logic`.
2. Run `uv run python tools/check_docs_quality.py`.

### Method

- One-sentence prose addition; land after both code commits so the sentence describes landed state.

### Details

- The generated API indexes are unaffected (the constant is private; `tools/generate_reference_table.py --check` stays green without regeneration).

## Compatibility considerations

- The sentence must not name the constant's exact value so future retuning (the `UNK-01` config alternative) never leaves this doc stale.

## Security considerations

- Documentation only.

## Rollback considerations

- Commit 3 reverts alone (Plan Release unit 2).

## Validation plan

- `uv run python tools/check_docs_quality.py`: green (AC-4).
- `git diff -- docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`: empty (AC-4).
- `rg -n "200" docs/23_agent/agent_04_01_state-and-persistence-state-model.md`: the new sentence adds no numeric value (REQ-006).

## Completion criteria

- The state-model doc names the cap and its service ownership without the number, and agent_07_07 is untouched (REQ-006; AC-4).

## Out of Scope

- agent_07_07, `docs/23_agent/agent_03_01_turn-processing-flow-overview.md`, and any new tables or pages.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the cap sentence to the Session Title Generation Fallback Logic section | Pending | — | — | REQ-006; commit 3; Plan step 4 |
| 2 | Run the docs gate and confirm the agent_07_07 no-edit finding | Pending | — | — | AC-4 |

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
- **Requirement ID**: REQ-006
- **Source issue**: issues/20261214-111834_sessrev010_name-title-truncation-caps.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-182134_sessrev010_name-title-truncation-caps.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-053236
- **Related target files**: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
