## Goal

Qualify the one present-tense statement in the Session-DB document that the Known Issues ledger
contradicts — `:55` "No JSONL file exists for Agent memory" — with the `SHARED-003` record that the JSONL
store and the `/memory` command are still implemented, while keeping the already-correct delegation and
archive-and-recreate statements unchanged (`REQ-002`, `REQ-007`).

## Scope
**Release unit**: N/A: no release unit; documentation-only change

Plan Phase 1. One bullet at `docs/23_agent/agent_09_01_data-layer-session-db.md:55` is rewritten inside
the `### Episodic Memory Ownership` list. `:58` and `:64` stay byte-identical. Same commit as procedures
01, 03, 04 and 05.

## Assumptions

- Re-verified 2026-11-30 at `db652d4d4`. The Plan's original target — a sentence saying the Session DDL
  "must match" the Episodic Memory schema — does not exist in this file, at the Plan's evidence revision
  `704137d8f` or at HEAD (`git log -S 'must match'` on the file returns nothing). What `:58` actually says
  is `Episodic table names and the provenance of each Episodic event are not defined here (SHARED-005).`,
  and `:64` already records the archive-and-recreate consequence with its ADR citation. Both are correct
  and are the text this procedure must not disturb.
- `:55` is the live defect: `No JSONL file exists for Agent memory, and Repository Context is not stored in
  the Session DB.` The second half is true: no Repository Context module or class exists under `scripts/`
  today. The first half states retired policy as
  present fact: `scripts/agent/memory/jsonl_store.py` exists, `scripts/agent/factory.py:46,202,212,274-278`
  builds a `JsonlMemoryStore` from `ctx.cfg.memory.memory_jsonl_dir`, and `config/agent.toml:90` still sets
  `memory_jsonl_dir = "/opt/llm/memory"`. `SHARED-003` records exactly this
  (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:209`).
- The `/memory` command is registered today (`scripts/agent/commands/registry.py:17,36,61`,
  `scripts/agent/commands/command_defs_list.py:163-206`), which is why the qualification names the command
  as well as the store. Procedure 05's fence test enumerates the same surface.
- `SHARED-003`'s label is the wording to use; `docs/23_agent/agent_11_01_memory-overview-and-modes.md:118`
  already states "the code still implements the old memory model (SHARED-003)", and `:57` states the
  retention undecided state `(SHARED-005)` and `(SHARED-004)`. The two documents must not disagree.
- The file is 8477 B, well under `MAX_SIZE` 32768 (`tools/check_docs_structure.py:41`), so no size
  exception is involved.
- `check_docs_consistency.py --domain agent` reports one pre-existing WARNING today
  (`agent_14_reference-api-subpackages-generated.md:49`, an unregistered `/db` command reference). This
  procedure must not add a second finding; the baseline count is one.

## Design decisions

- Change only the first half of `:55`, in place, keeping the bullet's position in the `### Episodic Memory
  Ownership` list: the list states the approved policy, and the fix is to mark the JSONL clause as the
  policy's target rather than as the current state. Rewriting the whole list would move statements that
  `REQ-007` and the frozen row keep unchanged.
- Name the deviation with its ledger ID and a "not yet removed" clause instead of restating the file
  inventory: the inventory lives in `SHARED-003` (procedure 03), and duplicating a file list here creates
  a second place that goes stale at cutover.
- Keep the policy framing of the bullet ("Episodic Memory is the Agent's only persistent long-term memory",
  `:52`) as the normative statement and attach the status to the JSONL clause only, so the document does
  not read as though the approved model is optional.

## Alternatives considered

- Delete the `:55` bullet: rejected, the bullet is the policy statement the ADR approved
  (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:140`), and deleting it would remove the rule
  the cutover has to satisfy.
- Rewrite `:55` as "no JSONL file should exist" with no ledger reference: rejected, that keeps the
  document and the code in visible contradiction with no pointer to the tracked deviation, which is what
  AC-2 requires to be closed.
- Also edit `agent_04_03_state-and-persistence-platform-databases.md:65`, which already labels
  `prune_old_memories()` as removal-pending under `SHARED-003`: rejected, that file is not a frozen row of
  this Plan and its text is already correct.

## Implementation
### Target file
`docs/23_agent/agent_09_01_data-layer-session-db.md`

### Procedure

1. Read `:52-58` and `:64` before editing, and confirm `:58` and `:64` are the delegation and
   archive-and-recreate statements this Plan keeps.
2. Rewrite the first clause of `:55` so the JSONL statement reads as the approved target with its
   implementation status: the Session DB holds no JSONL for Agent memory under the approved model, and the
   JSONL store and the `/memory` command are still present in code today (`SHARED-003`).
3. Leave the second clause ("Repository Context is not stored in the Session DB") unchanged.
4. Leave `:48`, `:52`, `:54`, `:56`, `:58`, `:62`, `:64`, and `:66` byte-identical, and add no new section
   or link.
5. Run the validation plan below.

### Method

```markdown
# :55 (Before -> After, inside the existing bullet).
# Before:
- No JSONL file exists for Agent memory, and Repository Context is not stored in the Session DB.
# After:
- The approved model keeps no JSONL file for Agent memory; the JSONL store and the `/memory` command are
  still implemented today and are tracked as removal-pending (SHARED-003). Repository Context is not
  stored in the Session DB.
```

### Details

- The After text is a shape, not a literal: keep the bullet's single-line style used by `:54` and `:56`, and
  keep the parenthetical ledger-ID form the sibling documents use (`(SHARED-003)`), which is how `:48` and
  `:58` already cite `SHARED-005`.
- Write the ledger ID as plain text, not as a Markdown link: `check_docs_structure.py`'s `check_links()`
  resolves every link target (`tools/check_docs_structure.py:223-246`) and a new link from `docs/23_agent/`
  to the governance ledger would be a new reachability obligation in a document whose `related:` list does
  not contain it.
- Do not write any Episodic table or column name, and do not state a retention period: `REQ-007` and
  `SHARED-005` keep both undecided, and `:58` is the sentence that records that undecided state.
- Do not add a "current implementation" heading: `check_docs_quality.py` gates heading placement and
  section shape, and the document's section set is fixed by its `related:` front matter at `:8-12`.

## Compatibility considerations

- Procedure 03 enlarges `SHARED-003` with the removal inventory this bullet now points at; the two must land
  in the same commit so the pointer resolves to an entry that actually lists the surface.
- `docs/23_agent/agent_09_01_data-layer-session-db.md` is not a frozen target of any other open Plan
  (`tools/check_plan_target_overlaps.py --plan plans/20261128-223708_adrr010_agent-memory-schema.md` reports
  its single overlap on `tools/_docs_size_exceptions.py`), so no ordering constraint applies to this file.
- `docs/23_agent/agent_11_01_memory-overview-and-modes.md:55` states the same policy for the Agent memory
  surface ("It has no user-facing add, list, search, pin, delete, prune, or rebuild operation") and `:118`
  records that the code still implements the old model; that document is consistent today and is not edited
  by this Plan.
- CI trigger: `docs/23_agent/agent_*.md` changes run `agent-docs-consistency.yml` (`:6-7`, `:11-12`), whose
  docs steps run `check_docs_structure.py` and `check_docs_consistency.py --domain agent` (`:35`).

## Security considerations

`N/A: documentation status statement. Its value is that an operator no longer reads a retired recovery
path (memory JSONL) as an available one, which is the impact SHARED-003 records at
docs/00_governance/governance_03_issue-and-uncertainty-management.md:210.`

## Rollback considerations

`N/A: revert the commit` (one bullet). Reverting only this file leaves the document asserting a state the
ledger contradicts, which AC-2 exists to close.

## Validation plan

1. `uv run python tools/check_docs_structure.py "docs/**/*.md" --check-duplicates` -> the finding set gains
   no entry for this file and no size breach. (correction 20261130-215300, from Step 3a: the command does not
   exit 0 today — it reports 86 pre-existing duplicate-link findings across `docs/`; the same command without
   `--check-duplicates` exits 0. CI runs the duplicate check as a `continue-on-error` step
   (`governance-docs-consistency.yml:92,95`) and the blocking structural step at `:89` without the flag.)
2. `uv run python tools/check_docs_quality.py` -> exit 0 ("No issues found" today).
3. `uv run python tools/check_docs_consistency.py --domain agent` -> still exactly one WARNING, the
   pre-existing `agent_14_reference-api-subpackages-generated.md:49` finding; no new ERROR or WARNING from
   this file (AC-2).
4. Text check: `grep -n "must match" docs/23_agent/agent_09_01_data-layer-session-db.md` stays empty, and
   `grep -n "SHARED-005" docs/23_agent/agent_09_01_data-layer-session-db.md` still matches `:48` and `:58`
   unchanged (AC-2, AC-7).
5. `git diff` for this file shows one changed bullet and no other hunk (AC-2).

## Completion criteria

- `:55` no longer states the retired memory surface as present fact, and names `SHARED-003` as the tracked
  deviation (AC-2).
- `:58` and `:64` are unchanged, so the delegation state and the archive-and-recreate consequence stay as
  written (AC-2, AC-7).
- The document names no canonical Episodic table, column, retention period, or configuration key (AC-7).
- The checkers in the Validation plan report no finding for this file beyond the pre-existing agent-domain
  WARNING and the pre-existing 86-finding duplicate-link baseline (correction 20261130-215300).

## Out of Scope

- Editing `:58`, `:64`, or any other statement in the document.
- Any change to `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `agent_07_10`, `agent_08_01`,
  `agent_08_03`, or `agent_10_06`, which describe the legacy surface as it currently exists and change with
  the gated cutover instead.
- Removing the JSONL store, the `/memory` command, or the configuration keys (`REQ-007`: blocked by ADR-008
  Decision Detail #27, `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:143`).
- Editing the `SHARED-004` entry's `Observed Implementation` line
  (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:229`), which the Plan records as
  UNK-06 for a maintainer decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm `:58` and `:64` are the statements this Plan keeps | Completed | 20261130-215244 | 20261130-215309 | REQ-002 - Files: docs/23_agent/agent_09_01_data-layer-session-db.md. Step 3a: :58 and :64 confirmed as the delegation and archive-and-recreate statements; no Repository Context module or class under scripts/ (grep 0 hits); JsonlMemoryStore at factory.py:46,202,212,274-278 and config/agent.toml:90 confirmed; /memory registered at registry.py:17,36,61. Validation-plan item 1 corrected: duplicate-link baseline is 86 pre-existing findings, not exit 0. |
| 2 | Rewrite the `:55` JSONL clause with its implementation status | Completed | 20261130-215309 | 20261130-215309 | REQ-002/AC-2 - bullet rewritten in place; SHARED-003 written as plain text (no link); the second clause unchanged; :48 :52 :54 :56 :58 :62 :64 :66 byte-identical. |
| 3 | Run the docs structure, quality, and agent-domain checkers | Completed | 20261130-215309 | 20261130-221546 | REQ-002/AC-2 - documentation-only case. Checkers: check_docs_structure --check-duplicates 86 findings equal to the pre-existing baseline with no entry for this file; without the flag exit 0; check_docs_quality exit 0; check_docs_consistency --domain agent only the pre-existing WARNING at agent_14:49; check_docs_content_policy --strict pre-existing 1 warning unchanged; check_db_separation and check_needs_confirmation_inventory exit 0. Test run: no test change needed, so the batch-end run stands in for it - full suite 17051 passed 4 skipped exit 0, diff-cover exit 0 with no covered source lines in the diff. grep 'must match' empty; SHARED-005 matches unchanged at :46 :48 :58; git diff one changed bullet. |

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
- **Requirement ID**: `REQ-002` (the Session-DB document states the verified delegation state); `REQ-007` (nothing in this Plan decides a shape)
- **Source issue**: issues/done/20261125-103316_adrr010_agent-memory-schema.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-223708_adrr010_agent-memory-schema.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-103056
- **Related target files**: `docs/23_agent/agent_09_01_data-layer-session-db.md`
