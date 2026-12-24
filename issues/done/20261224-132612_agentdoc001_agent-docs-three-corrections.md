# Correct three statements in the Agent documentation set

## Priority
Low

## Summary
A review of `docs/23_agent/` found three inaccurate statements: the platform database definition in `agent_04_03`, the chapter file index of `agent_07_01`, and the circuit breaker wording in `agent_11_01`. Correct them in one documentation change.

## Background
- Review scope: the 44 files of `docs/23_agent/`. Mechanical checks were clean (`uv run python tools/check_docs_structure.py "docs/23_agent/*.md"`, `uv run python tools/check_docs_consistency.py --domain agent`, `uv run python tools/check_docs_content_policy.py`); every cited `scripts/`, `tests/`, `tools/`, `config/` path exists; every class and function name cited in hand-written chapters exists in code or tests except the two named as removed (`JsonlMemoryStore`, `MemoryEntry`); documented config defaults match `config/agent.toml` (ad hoc scripts of this review, Derived). The body of chapters 03 to 06, 08, 09, and most of 10 was not read in full.
- Finding 1 (`docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` line 38): the text says the scoped term `platform database` names "the four databases that have path keys in the DB-layer configuration". Only `rag.sqlite`, `session.sqlite`, and `workflow.sqlite` have path keys in the DB-layer configuration; the path of `eventbus.sqlite` is `db_path` in `config/eventbus.toml` (Explicit in code of the docs: `docs/41_db/db_08_active_databases.md` line 33, `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` line 34, `docs/01_overview/overview_02_files.md` line 120, which already use the corrected wording). This file was not reached by the earlier platform-database wording change (see `plans/done/20261224-114058_adrfu002_platform-database-term.md`).
- Finding 2 (`docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md` lines 38 and 39): the file index describes `agent_07_08` as "Context, Plan" and `agent_07_09` as "Debug, Compact". `/compact` is documented in `agent_07_08` (table row at line 39) and `agent_07_09` documents only `/debug`. The file is also a per-chapter file index, which `docs/23_agent/agent_00_document-guide.md` (Document Set Chapters) says is not kept: "The per-chapter file list is not repeated here; use the directory listing." Eleven documents cite `agent_07_01` (`rg -l "agent_07_01" docs`), mostly in front matter `related` lists.
- Finding 3 (`docs/23_agent/agent_11_01_memory-overview-and-modes.md` line 93): the Degraded mode bullet says the circuit breaker threshold "can be configured in `embedding_client.py`". The values are defaults of the dataclass `EmbeddingClientConfig` in `scripts/agent/memory/embedding_client.py` (`circuit_open_after: int = 3`, `circuit_reset_sec: float = 60.0`); no other module or config file sets them (`rg -n "circuit_open_after|circuit_reset_sec" scripts config` finds only that file), so they are code defaults and not a configuration key.
- Adversarial note for the implementer: `agent_07_10` keeps a legacy `/memory` table on purpose until SHARED-003 is resolved; do not remove it in this issue.
- Adversarial verification (2026-12-24, issue-to-plan): finding 1 and finding 3 are confirmed. `rg -n "path keys" docs` shows `agent_04_03` is the only document still using the four-path-key wording; `scripts/agent/factory.py` (lines 232 to 237) builds `EmbeddingClientConfig` with only `embed_url`, `timeout`, and `local_only`, so the circuit breaker values are the code defaults in production, not configuration.
- Finding 2 is narrowed. The claim that the file index contradicts the document guide was overstated: `agent_00` states that the guide itself does not repeat the per-chapter file list; it does not forbid a chapter-level index, and `agent_07_01` is that index by design. `tests/docs/test_command_docs_sync.py` (line 58) reads `agent_07_01` as part of the active command docs, and eleven documents cite it. The defect is only the two wrong descriptions (`agent_07_08` omits `/compact`; `agent_07_09` is not `Debug, Compact`). Correction at implementation time: `agent_07_09` also has a `Compact Category` section, so the existing descriptions (`Context, Plan` and `Debug, Compact`) were accurate and Finding 2 is not confirmed; no edit was made to `agent_07_01`.

## Problem
Three statements describe the repository wrongly or contradict the document guide: a four-path-key claim, a stale chapter index, and a "configurable" label for code defaults.

## Reason for Change
Low: each error misleads only a reader of that paragraph, but all three are cheap to fix and the first is a leftover of a wording change already made elsewhere.

## Implementation Intent
- `agent_04_03`: reword the sentence to the db_08 wording: the scoped term names four databases, `rag.sqlite`, `session.sqlite`, and `workflow.sqlite` with path keys in the DB-layer configuration, and `eventbus.sqlite` whose path is `db_path` in `config/eventbus.toml`.
- `agent_07_01`: correct the two descriptions only: `agent_07_08` is `Slash commands: Context, Compact, Plan` and `agent_07_09` is `Slash commands: Debug`; keep the table, the file, and its front matter. Do not delete the index.
- `agent_11_01`: state that the breaker opens after consecutive failures and resets after a delay, both being defaults of `EmbeddingClientConfig` that the Agent does not override and not configuration keys, without repeating the numbers.

## Target Files or Areas
- `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`
- `docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md`
- `docs/23_agent/agent_11_01_memory-overview-and-modes.md`

## Required Changes
- Apply the three rewordings above.
- Re-read the three paragraphs first and confirm each finding at the time of editing (line numbers are as of the review); confirm in `scripts/agent/commands/command_defs_list.py` and the chapter tables which file documents which command before writing the descriptions.

## Constraints
- Documents are written in English; do not rename or delete any file; no code change.
- No ADR change.

## Acceptance Criteria
- `agent_04_03` contains no statement that all four platform databases have DB-layer path keys.
- `agent_07_01` describes `agent_07_08` and `agent_07_09` as the files document them; the table still exists.
- `agent_11_01` does not call the breaker threshold configurable.
- `uv run python tools/check_docs_structure.py "docs/23_agent/*.md"`, `uv run python tools/check_docs_consistency.py --domain agent`, `uv run pytest tests/docs/test_command_docs_sync.py -q`, and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
Not required: documentation only.

## Documentation Impact
The three files above.

## Out of Scope
- The legacy `/memory` table in `agent_07_10` (tracked by SHARED-003).
- Unread chapters and any semantic comparison beyond the three findings.

## Dependencies
- N/A: none (sibling check: `uv run python tools/view_workitem.py list --dir all --since 20261124 --grep "platform database|agent_07_01"` shows only archived items).

## Unresolved Questions
- Whether the approval gate scope in `agent_06_02` (MEDIUM and HIGH risk only) matches `scripts/agent/tool_approval.py` is Needs confirmation; it was not compared in this review and is not part of this issue.

## AI Implementation Instruction
Edit the three files only. For `agent_07_01`, keep the file and its front matter so that existing `related` entries still resolve.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-132612
- **Related target files**: `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`, `docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`
