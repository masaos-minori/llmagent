## Goal

State the retention policy in the memory overview as design intent, and reword the sentence that says no command can delete Episodic Memory so the maintenance run is described as a maintenance operation rather than a user-facing CRUD operation (REQ-003, REQ-004, REQ-008, REQ-015; AC-02, AC-09, AC-10).

## Scope
**Release unit**: evidence and governance

## Assumptions

- The three cited lines are the only places this document states the retention policy, and all three currently say the period values are undecided, which is the statement the plan's decisions replace.
- No numeric value is written here: `skills/DESIGN.md` "No concrete configuration values" forbids copying configuration values into design documents, so the periods are described by pointing at the owning configuration file, not by restating them.
- The unresolved recurrence step stays pointed at the `Needs confirmation` entry added by Plan row 28, because its value is not approved (UNK-001, non-blocking).
- Field names are those proposed by procedure 02; non-blocking `Needs confirmation`.
- The module is not near its size ceiling: `docs/23_agent/agent_11_01_memory-overview-and-modes.md` is 10415 B against `tools/check_docs_structure.py`'s `MAX_SIZE` (`tools/check_docs_structure.py:41`), and has no entry in `tools/_docs_size_exceptions.py`.

## Design decisions

- The three lines are reworded in place rather than replaced by a new section, because the document already owns the retention statement and the event-type taxonomy; a new section would duplicate it.
- The protection order is stated as precedence (state, importance, relation, then age), which is design intent, and the fail-closed behavior for an event type absent from the mapping is stated as a policy consequence, which is what `skills/DESIGN.md` Docs content policy retains.
- The line at `docs/23_agent/agent_11_01_memory-overview-and-modes.md:32` keeps the sentence "Deleting, purging, loading, exporting, undoing, or compressing a session does not modify it" unchanged; only the deletion-authority clause is reworded, so the session/memory boundary statement stays the same as the one `agent_04_01` owns.

## Alternatives considered

- Moving the retention statement to the memory operations chapter: rejected, this document owns the event-type taxonomy and the lifecycle statement, and moving it would break the cross-reference the plan's acceptance criteria check.

## Implementation
### Target file
`docs/23_agent/agent_11_01_memory-overview-and-modes.md`

### Procedure
- Reword the deletion-authority clause at `docs/23_agent/agent_11_01_memory-overview-and-modes.md:32` so deletion happens only through the maintenance run, which is recorded as a job and is not a user-facing operation.
- At the same line, replace "the period values are undecided (SHARED-005)" with the statement that the periods are configured per event type in the owning configuration file, and state the protection precedence.
- At `docs/23_agent/agent_11_01_memory-overview-and-modes.md:57`, replace the undecided-periods and not-implemented statements with the implemented policy: per-type periods, state-aware protection, fail-closed on an event type not in the mapping.
- At `docs/23_agent/agent_11_01_memory-overview-and-modes.md:119`, keep the entry pointing at SHARED-005 only for the part that stays unresolved, the recurrence step, and cross-reference the `Needs confirmation` entry added by Plan row 28.

### Method

- Three sentence edits; no new section, no change to the document structure, front matter, or Keywords section.

### Details

- The lines must not name numeric periods; the values live in `config/agent.toml` (Plan row 6).
- The unimplemented claim at `:57` ("the retention itself is not implemented (SHARED-004)") becomes false once the engine (Plan row 7) and its contract test (Plan row 21) land, so this row runs after them, in the same change set as Plan row 28.
- `docs/23_agent/agent_11_01_memory-overview-and-modes.md:55` ("It has no user-facing add, list, search, pin, delete, prune, or rebuild operation") stays as it is: the run is a maintenance operation reached through the command group, not a memory CRUD operation, so the statement remains true.
- The existing warning at `tools/check_docs_content_policy.py` in another document is unrelated to this row; the corpus check must stay at that single finding.

## Compatibility considerations

- `tests/agent/memory/test_memory_docs_examples.py` verifies documented memory behavior against the code; the reworded sentences describe behavior the engine implements, so the test stays green only after Plan row 7 lands.
- No entry in this document is a numeric claim, so no test pins its wording.

## Security considerations

N/A: documentation only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Documented memory behavior matches code | `uv run pytest tests/agent/memory/test_memory_docs_examples.py` | Pass |
| Content policy | `uv run python tools/check_docs_content_policy.py` | No new finding |
| Docs structure and consistency | `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_consistency.py --domain agent` | Pass |

## Completion criteria

The three cited lines state the implemented policy without numeric values, the deletion sentence describes the maintenance run as a maintenance operation, the unresolved recurrence step points at the `Needs confirmation` entry, and the docs gates report no new findings.

## Out of Scope

- The configuration key table, which is Plan row 30.
- The governance entries and the `Needs confirmation` registration, which are Plan row 28.
- The event-type taxonomy itself, which this document already owns and is not changed.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the three cited lines | Completed | 20261203-144755 | 20261203-144755 | Step 1 executed on the three cited lines: the deletion-authority clause now states deletion happens only through the retention run recorded as a maintenance job, the two undecided-period statements state the configured per-type periods and the protection precedence, and the Known Limitations line points at SHARED-005 and NC-005 only for the recurrence step. No numeric period is written, as the procedure requires. |
| 2 | Run the memory docs test, the content-policy check, and the docs gates | Completed | 20261203-144755 | 20261203-144755 | Step 2 executed. tests/agent/memory/test_memory_docs_examples.py passes 21 tests, check_docs_content_policy reports only the pre-existing warning in the unrelated MCP chapter, check_docs_structure passes, and check_docs_consistency --domain agent reports no finding. The NC-005 Line Number field reads 119, which is the line this procedure edited, so the inventory entry and the document agree. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The wording cannot state an approved policy until the periods are approved and the engine exists (Plan row 7) | Yes | 2026-12-03: the engine and the approved values exist; only the recurrence step stays unapproved, recorded as NC-005 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no Unknown or Risk issue file is filed for this row | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003`, `REQ-004`, `REQ-008`, `REQ-015` (the memory overview statement of the policy and the unresolved value)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `docs/23_agent/agent_11_01_memory-overview-and-modes.md`
