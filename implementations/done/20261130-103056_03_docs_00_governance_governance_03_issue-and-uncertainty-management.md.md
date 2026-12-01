## Goal

Enlarge the `SHARED-003` Known Issue entry into an honest removal inventory: the four coupled removal
layers with their audited file counts, the three age-deletion sites and the Decision Detail #23 rule they
contradict, the one-cutover indivisibility, and the ADR-008 Decision Detail #27 gate that blocks the
removal, keeping the entry `open` and `SHARED-004` and `SHARED-005` untouched (`REQ-004`, `REQ-005`).

## Scope
**Release unit**: N/A: no release unit; documentation-only change

Plan Phase 2. One entry — `docs/00_governance/governance_03_issue-and-uncertainty-management.md:194-212` —
is rewritten in place. `SHARED-004` (`:214-233`) and `SHARED-005` (`:234-253`) are not edited, and no other
entry, heading, or Part heading changes. Procedure 04 re-records the size record this edit pushes past in
the same commit.

## Assumptions

- Re-verified 2026-11-30 at HEAD (correction 20261130-215500, from Step 3a): `SHARED-003` starts at `:194`
  (`#### SHARED-003`), carries 17 `- **Field:**` bullets (`:196-212`; `:213` is the blank line before
  `SHARED-004`), and `Status: open` is written `- **Status**: open` at `:198` — the colon sits outside the
  bold, which is the form `tools/check_issue_inventory_conformance.py`'s `_STATUS_BULLET_RE` (`:71`) parses.
  Preserve that form byte-for-byte.
- Part 1 entries must carry exactly 17 field bullets (`required_by_part` at
  `tools/check_issue_inventory_conformance.py:322`); adding a field (for example a "Removal Layers" bullet)
  is a finding. The inventory goes inside the existing `Summary`, `Current Description`, `Observed
  Implementation`, `Impact`, and `Recommended Action` fields.
- Audited layer counts (measured 2026-11-30, `__pycache__` excluded):
  - Session schema and storage services: 6 files — `scripts/db/schema_sql.py`, `store_impl.py`,
    `store_protocols.py`, `maintenance.py`, `session_consistency.py`, `__init__.py`.
  - Agent memory modules: 25 `.py` modules under `scripts/agent/memory/`; 16 reference `pinned` or the
    `semantic` type; `jsonl_store.py`, `import_ops.py`, `pin_ops.py`, `config_path.py`, and `rebuild_ops.py`
    implement only the retired surface; `scripts/agent/factory.py:46,202,212,274-278` builds a
    `JsonlMemoryStore` from `memory_jsonl_dir`.
  - Configuration keys and builders: 4 files — `config/agent.toml:90,100,101` (`memory_jsonl_dir`,
    `memory_retention_days`, `memory_max_pinned`), `scripts/agent/config_dataclasses.py:215,230,232`,
    `scripts/agent/config_section_builders.py:194,215-216,224,233-234`, and
    `scripts/agent/commands/cmd_config_display.py`.
  - `/memory` command path: 7 files — the CommandDef at `scripts/agent/commands/command_defs_list.py:163-206`
    (`name="/memory"` at `:164`, handler `"_cmd_memory"` at `:167`), wired through
    `scripts/agent/commands/registry.py:17,36,61` to `cmd_memory.py`, `memory_data_ops.py`,
    `memory_rebuild_ops.py`, `memory_status.py`, and `enums.py`.
- The three age-deletion sites named by the frozen row are `scripts/db/store_impl.py:177-213`
  (`delete_memories_before`; `pinned = 0` guards at `:188,198`; deletions across `memories`,
  `memories_fts`, `memories_vec`, and `memory_links` at `:197-210`), `scripts/db/store_protocols.py:144-154`
  and `:157-170` (`MemoryDeleteResult`, `MemoryDeleteStore`), and `scripts/db/maintenance.py:601-637`
  (`prune_old_memories`). Each deletes on elapsed age alone, which
  `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:139` (Decision Detail #23: "Episodic Memory
  retention is state-aware") forbids.
- The gate is quoted, not inferred: `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:143`
  (Decision Detail #27) and the Approval Record line at `:425` ("Destructive implementation stays blocked
  until every required decision is recorded in its ADR Approval Record"). The corresponding approval bullets
  are at `:418-419`.
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` measures 38712 B against the 41548 B
  ceiling at `tools/_docs_size_exceptions.py:164` (2836 B of headroom). The rewritten entry must stay inside
  that headroom; procedure 04 records the before and after byte counts.
- `tools/check_issue_inventory_conformance.py` already exits 1 at HEAD with one pre-existing error:
  `governance_03_issue-and-uncertainty-management.md:664: AAL-042: expected 6 fields, found 7` (Part 4
  entries require 6 bullets, `tools/check_issue_inventory_conformance.py:322`; the entry gained an
  `Implementation status` bullet in `4208eb063`). That finding is not this procedure's to fix: the frozen
  row names only `SHARED-003`. The gate baseline is therefore one error, and this procedure must not add a
  second.
- `tools/check_known_deviation_sync.py` compares the ADR `## Known Deviations` bullets
  (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:373-377`) against ledger IDs; it passes
  today and this procedure changes no ID and no bullet.

## Design decisions

- Rewrite the five prose fields (`Summary`, `Current Description`, `Observed Implementation`, `Impact`,
  `Recommended Action`, `:207-211`; correction 20261130-215500, from Step 3a: the entry's 17 bullets run
  `:196-212` and `:213` is the blank line, so an earlier `:196-213` citation here was off by one) and leave
  the twelve identity fields (`ID`, `Title`, `Status`, `Severity`, `Area`, `Type`, `Source`, `Owner`,
  `First Found`, `Target`, `Related`, `Resolution Target`) byte-identical: the ADR Known Deviations hook and
  the ledger's Part 1 ordering depend on the identity fields, and `Title` is
  what `check_known_deviation_sync.py` matches against.
- Put the layer inventory in `Observed Implementation` (the field that already reports what the code does)
  and the indivisibility plus the gate in `Summary` and `Recommended Action`: the ledger's field semantics
  keep "what exists", "what is decided", and "what must happen" separate, and a reader who lands on the
  ADR bullet is routed to `Observed Implementation` first.
- Write counts as audited measurements with their citation, not as rounded descriptions: the entry today
  says "`scripts/agent/memory/` and the session schema still contain the old memory model", which is the
  vagueness REQ-005 closes.
- Record the Decision Detail #23 contradiction inside `Observed Implementation` next to the three sites, so
  the rule each site breaks is readable in the same field rather than only in the ADR.
- Do not touch `SHARED-004`'s `Observed Implementation` line at `:229` ("No Episodic retention or purge
  exists in code"), even though the three age-deletion sites contradict it: the frozen row forbids editing
  `SHARED-004`, and the Plan records the choice as UNK-06 for a maintainer decision. Naming the sites in
  `SHARED-003` is the honest half this Plan is allowed to write.

## Alternatives considered

- Add a `- **Removal Layers:**` bullet: rejected, Part 1 entries are pinned at 17 field bullets
  (`tools/check_issue_inventory_conformance.py:322`), so a new field is a conformance finding and a change
  to the ledger's template rather than a change to one entry.
- Split the inventory into a new `SHARED-009` entry: rejected, `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:373`
  cites `SHARED-003` as the deviation, and a second entry would leave the ADR bullet pointing at a record
  that no longer states the surface.
- Rewrite `SHARED-004:229` in the same edit because it is factually contradicted: rejected per the frozen
  row and UNK-06; that entry's status is a maintainer decision, and editing it here would also change the
  `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:374` Known Deviations pairing.
- Fix the pre-existing `AAL-042` field-count error while editing the same file: rejected as out of scope
  (unrelated entry, Part 4 rule); it is registered as a Work Item in this document and reported to the
  maintainer instead.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure

1. Measure and record the file's byte size before the edit (`stat -c "%s"`), and re-read `:194-212` together
   with the four layer counts from the Assumptions.
2. Rewrite `Summary` (`:207`) so it states the four layers with their file counts, the one-cutover
   indivisibility, and the Decision Detail #27 gate.
3. Rewrite `Current Description` (`:208`) to name Decision Detail #24 as the approved model, Decision Detail
   #23 as the retention rule, and Decision Detail #27 (`:143`) as the gate, with the ADR line citations.
4. Rewrite `Observed Implementation` (`:209`) into the four layer enumerations with their file citations,
   then the three age-deletion sites with the Decision Detail #23 contradiction stated in the same field.
5. Rewrite `Impact` (`:210`) to cover both halves the inventory exposes: a recovery source the ADR no longer
   recognizes, and age-only deletion that Decision Detail #23 forbids.
6. Rewrite `Recommended Action` (`:211`) to name the owner Issues (amem003 for the canonical shape and the
   `memory_links` disposition, amem008 for the cutover), the removal of the three age-deletion sites, and
   the fence test procedure 05 adds.
7. Leave `ID`, `Title`, `Status`, `Severity`, `Area`, `Type`, `Source`, `Owner`, `First Found`, `Target`,
   `Related`, and `Resolution Target` byte-identical; leave every other entry, heading, and Part heading
   byte-identical.
8. Measure the file again and hand both numbers to procedure 04 (same commit).
9. Run the validation plan below.

### Method

```markdown
# :207 Summary (Before -> After, single bullet, single line).
# Before:
- **Summary:** ADR-008 no longer permits Semantic Memory, memory JSONL, pin state, manual memory writes, or /memory data (INV-20 to INV-22), but the Agent code still implements them.
# After (shape):
- **Summary:** ADR-008 no longer permits Semantic Memory, memory JSONL, pin state, manual memory writes, or /memory data (INV-20 to INV-22), and the code still implements them across four coupled layers: the session schema and storage services (6 files under `scripts/db/`), the Agent memory modules (25 modules under `scripts/agent/memory/`, 16 referencing `pinned` or the `semantic` type), the configuration keys and builders (4 files), and the `/memory` command path (7 files). The layers are one cutover: removing part of them leaves a half-retired surface, and Decision Detail 27 blocks the destructive removal until the decisions it names are recorded.

# :209 Observed Implementation (Before -> After, shape).
# Before:
- **Observed Implementation:** `scripts/agent/memory/` and the session schema still contain the old memory model, the JSONL store, and the /memory command; ...
# After (shape, one field, semicolon-separated enumerations):
- **Observed Implementation:** Session schema and storage services: `scripts/db/schema_sql.py` declares `memories` (`:100-118`), `memories_fts` (`:119-124`), `memory_links` (`:125-129`), and `memories_vec` (`:142-146`), with the `semantic` alternative of the `memory_type` CHECK (`:102`) and the `pinned` column (`:115`); `store_impl.py`, `store_protocols.py`, `maintenance.py`, `session_consistency.py`, and `__init__.py` maintain that shape. Agent memory modules: ... Configuration keys and builders: ... Command path: `scripts/agent/commands/command_defs_list.py:163-206` (`name="/memory"` at `:164`) wired through `scripts/agent/commands/registry.py:17,36,61` to `cmd_memory.py`, `memory_data_ops.py`, `memory_rebuild_ops.py`, `memory_status.py`, and `enums.py`. Age-based purge: `scripts/db/store_impl.py:177-213` (`delete_memories_before`, `pinned = 0` guards at `:188,198`), `scripts/db/store_protocols.py:144-154,157-170` (`MemoryDeleteResult`, `MemoryDeleteStore`), and `scripts/db/maintenance.py:601-637` (`prune_old_memories`) each delete on elapsed age alone, which Decision Detail 23 (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:139`) forbids.
```

### Details

- The After blocks are shapes, not literals: keep every field as one `- **Field:**` bullet on one physical
  line, as the neighbouring entries at `:96-112` do, and keep the ledger's citation style (backticked path
  plus colon line list, no Markdown link) so `check_docs_structure.py`'s `check_links()`
  (`tools/check_docs_structure.py:223`) sees no new link target.
- Keep the field names and their order exactly as `:196-213` lists them; the count gate counts bullets and
  the Part 1 status gate parses the `Status` bullet, so a rename or reorder is a finding.
- Use "Decision Detail 23" and "Decision Detail 27" in the ledger's existing style (the entry today writes
  "Decision Detail 24" without a `#`), and keep the invariant range wording `INV-20` to `INV-22` unchanged in
  `Summary`.
- `ADR-008 INV-22` status stays `Not verified` (`docs/10_adr/adr_01_index.md:223`): this procedure writes no
  matrix row and no verification claim (`REQ-007`).

## Compatibility considerations

- Procedure 04 must land in the same commit: the ledger grows and `tools/_docs_size_exceptions.py:164` is the
  record that keeps `check_docs_structure.py`'s size check (`:81`) honest about that growth.
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` and
  `tools/_docs_size_exceptions.py` are both frozen rows of this Plan and `tools/_docs_size_exceptions.py` is
  also a frozen row of `plans/20261129-092633_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md`
  (`tools/check_plan_target_overlaps.py --plan` reports that one overlap). If adrr012 lands first, re-read
  `:155-164` before editing: its comment block and its ceiling values may already have moved.
- The Procedures 01 and 02 documents cite `SHARED-003` as the label for the legacy shape; this entry is the
  record those labels point at, so the three documents land in one commit.
- `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md:65` already labels
  `prune_old_memories()` as removal-pending under `SHARED-003`; this entry must not contradict that wording,
  and that document is not edited.
- CI: `docs/00_governance/` and `tools/check_issue_inventory_conformance.py` changes trigger
  `.github/workflows/governance-docs-consistency.yml`, which runs
  `check_needs_confirmation_inventory.py`, `check_issue_inventory_conformance.py` (`:58`), and
  `check_known_deviation_sync.py` (`:63`) under `set -euo pipefail`; the pre-existing `AAL-042` finding makes
  that workflow red independently of this procedure.

## Security considerations

`N/A: documentation change. The record it adds is the one that tells an operator the age-purge sites delete
memory rows on elapsed age alone and that memory JSONL is no longer an approved recovery source, which is the
destructive behaviour SHARED-003 exists to expose.`

## Rollback considerations

`N/A: revert the commit` (one ledger entry, plus procedure 04's size record). Reverting this entry while
keeping procedures 01 and 02 leaves two documents pointing at an entry that does not state the surface they
label, which is the inconsistency this Plan closes.

## Validation plan

1. `uv run python tools/check_known_deviation_sync.py` -> exit 0 ("No issues found" today): every Known
   Issue ID the ADRs cite still resolves to exactly one entry and `SHARED-003`'s heading is unchanged (AC-5).
2. `uv run python tools/check_issue_inventory_conformance.py` -> the finding set stays exactly the one
   pre-existing `AAL-042: expected 6 fields, found 7` error at `:664`; no new finding, and `SHARED-003` still
   reports 17 fields (AC-5). The `AAL-042` repair is registered below as a Follow-up Work Item.
3. `uv run python tools/check_docs_structure.py "docs/**/*.md" --check-duplicates` -> exit 0, and the ledger
   stays within its recorded ceiling with procedure 04's value in place (AC-6). Correction 20261130-221100
   (Step 3a): this run is not clean at the Evidence revision — it reports 86 pre-existing duplicate-link
   findings and exits 1, and CI runs the duplicate-flag step as `continue-on-error`. The pass condition is
   that no new finding names this file; the size finding this procedure creates must be closed by
   procedure 04's value in the same commit.
4. `uv run python tools/check_docs_quality.py` -> exit 0 ("No issues found" today).
5. `grep -c "^#### SHARED-003$"` on the ledger returns 1, and `grep -c "^#### SHARED-00[45]$"` returns 2 with
   `:214-233` and `:234-253` byte-identical to `HEAD` (`git diff` shows one entry's changed field bullets and
   no other hunk) (AC-5).
6. `uv run python tools/check_db_separation.py` still prints "No violations found" — this procedure changes no
   code (AC-4).

## Completion criteria

- `SHARED-003` names the four removal layers with their audited file counts, states that they land as one
  cutover, and cites Decision Detail #27 as the gate (AC-5).
- `SHARED-003` names the three age-deletion sites and the Decision Detail #23 rule they contradict (AC-4).
- The entry keeps `Status: open`, its 17 field bullets, and its identity fields byte-identical;
  `SHARED-004` and `SHARED-005` are unchanged (AC-5).
- `check_known_deviation_sync.py` reports no finding and `check_issue_inventory_conformance.py` reports no
  finding beyond the pre-existing `AAL-042` error (AC-5).
- The before and after byte counts of the ledger are recorded and handed to procedure 04 in the same commit
  (AC-6).

## Out of Scope

- Editing `SHARED-004` (`:214-233`), `SHARED-005` (`:234-253`), or any other entry, including the
  pre-existing `AAL-042` field-count error.
- Changing the ADR `## Known Deviations` bullets (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:373-377`)
  or the invariant matrix rows (`docs/10_adr/adr_01_index.md:223`), which stay `Not verified` (`REQ-007`).
- Removing the JSONL store, the pin surface, the `/memory` route, the configuration keys, or the age-purge
  sites: blocked by Decision Detail #27 (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:143`).
- Writing an Episodic table, column, retention period, event category, or configuration key (`REQ-007`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Measure the ledger and re-read `:194-213` with the audited layer counts | Completed | 20261130-215618 | 20261130-215618 | REQ-005 - Files: docs/00_governance/governance_03_issue-and-uncertainty-management.md. Before byte size 38712. Step 3a corrections: field bullets are :196-212 (:213 is the blank line), Status bullet is at :198 not :197, prose fields are five not six. Layer counts re-verified at HEAD: 6 db files, 25 memory modules with 16 pinned/semantic, 4 config files, 7 command-path files. ADR-008 citations confirmed at :139 :140 :143 :425 and Known Deviations :373-377. |
| 2 | Rewrite `Summary` and `Current Description` | Completed | 20261130-221011 | 20261130-221011 | AC-5 - Summary names the four layers with the audited counts, the one-cutover indivisibility, and Decision Detail 27; Current Description names Decision Details 23 24 and 27 with ADR line citations. |
| 3 | Rewrite `Observed Implementation` with the four layers and the three age-deletion sites | Completed | 20261130-221011 | 20261130-221011 | AC-4 - Observed Implementation is the four layer enumerations plus the three age-deletion sites and the Decision Detail 23 contradiction in the same field. |
| 4 | Rewrite `Impact` and `Recommended Action` | Completed | 20261130-221011 | 20261130-221011 | AC-4 - Impact covers the recovery source and age-only deletion; Recommended Action names amem003 amem008 and the fence test procedure 05 adds. |
| 5 | Re-measure the ledger and hand the byte counts to procedure 04 | Completed | 20261130-221011 | 20261130-221011 | AC-6 - before 38712, after 42172, growth 3460 B; handed to procedure 04 in the same commit. |
| 6 | Run the ledger conformance and docs checkers | Completed | 20261130-221011 | 20261130-221011 | AC-5 - check_known_deviation_sync exit 0; check_issue_inventory_conformance reports only the pre-existing AAL-042 error at :664 and SHARED-003 still 17 fields; git diff one hunk at :207-211 with every identity field byte-identical and SHARED-004 SHARED-005 unchanged; check_docs_quality exit 0; dup check back to the 86-finding baseline with no new finding for this file after procedure 04's value; check_db_separation and check_needs_confirmation_inventory exit 0. The AAL-042 finding keeps the gate exit 1, see Blocker Log. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 6 | `tools/check_issue_inventory_conformance.py` exits 1 at HEAD on a pre-existing finding unrelated to `SHARED-003` (`governance_03_issue-and-uncertainty-management.md:664: AAL-042: expected 6 fields, found 7`), so the gate cannot report a clean baseline; the repair needs a maintainer decision about whether the entry drops the extra bullet or the Part 4 field count changes | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| Follow-up: repair the pre-existing `AAL-042` field-count finding at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:664` so `tools/check_issue_inventory_conformance.py` exits 0 | 6 | Governance gate repair | Completed | Repository owner | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-004` (the age-based deletion is named in the ledger with its three sites); `REQ-005` (`SHARED-003` records the four layers, the indivisibility, and the gate)
- **Source issue**: issues/done/20261125-103316_adrr010_agent-memory-schema.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-223708_adrr010_agent-memory-schema.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-103056
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
