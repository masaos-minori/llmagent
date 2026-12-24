## Goal
- Correct the platform database definition in `agent_04_03`, two file descriptions in `agent_07_01`, and the circuit breaker wording in `agent_11_01`.

## Priority
Low

## Scope
- **In-Scope**: One sentence in each of three Agent chapters.
- **Out-of-Scope**: Deleting `agent_07_01`, the legacy `/memory` table of `agent_07_10`, and any code change.
- **Dependencies**: N/A: none.


## Background
- Review scope: the 44 files of `docs/23_agent/`. Mechanical checks were clean (`uv run python tools/check_docs_structure.py "docs/23_agent/*.md"`, `uv run python tools/check_docs_consistency.py --domain agent`, `uv run python tools/check_docs_content_policy.py`); every cited `scripts/`, `tests/`, `tools/`, `config/` path exists; every class and function name cited in hand-written chapters exists in code or tests except the two named as removed (`JsonlMemoryStore`, `MemoryEntry`); documented config defaults match `config/agent.toml` (ad hoc scripts of this review, Derived). The body of chapters 03 to 06, 08, 09, and most of 10 was not read in full.
- Finding 1 (`docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` line 38): the text says the scoped term `platform database` names "the four databases that have path keys in the DB-layer configuration". Only `rag.sqlite`, `session.sqlite`, and `workflow.sqlite` have path keys in the DB-layer configuration; the path of `eventbus.sqlite` is `db_path` in `config/eventbus.toml` (Explicit in code of the docs: `docs/41_db/db_08_active_databases.md` line 33, `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` line 34, `docs/01_overview/overview_02_files.md` line 120, which already use the corrected wording). This file was not reached by the earlier platform-database wording change (see `plans/done/20261224-114058_adrfu002_platform-database-term.md`).
- Finding 2 (`docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md` lines 38 and 39): the file index describes `agent_07_08` as "Context, Plan" and `agent_07_09` as "Debug, Compact". `/compact` is documented in `agent_07_08` (table row at line 39) and `agent_07_09` documents only `/debug`. The file is also a per-chapter file index, which `docs/23_agent/agent_00_document-guide.md` (Document Set Chapters) says is not kept: "The per-chapter file list is not repeated here; use the directory listing." Eleven documents cite `agent_07_01` (`rg -l "agent_07_01" docs`), mostly in front matter `related` lists.
- Finding 3 (`docs/23_agent/agent_11_01_memory-overview-and-modes.md` line 93): the Degraded mode bullet says the circuit breaker threshold "can be configured in `embedding_client.py`". The values are defaults of the dataclass `EmbeddingClientConfig` in `scripts/agent/memory/embedding_client.py` (`circuit_open_after: int = 3`, `circuit_reset_sec: float = 60.0`); no other module or config file sets them (`rg -n "circuit_open_after|circuit_reset_sec" scripts config` finds only that file), so they are code defaults and not a configuration key.
- Adversarial note for the implementer: `agent_07_10` keeps a legacy `/memory` table on purpose until SHARED-003 is resolved; do not remove it in this issue.
- Adversarial verification (2026-12-24, issue-to-plan): finding 1 and finding 3 are confirmed. `rg -n "path keys" docs` shows `agent_04_03` is the only document still using the four-path-key wording; `scripts/agent/factory.py` (lines 232 to 237) builds `EmbeddingClientConfig` with only `embed_url`, `timeout`, and `local_only`, so the circuit breaker values are the code defaults in production, not configuration.
- Finding 2 is narrowed. The claim that the file index contradicts the document guide was overstated: `agent_00` states that the guide itself does not repeat the per-chapter file list; it does not forbid a chapter-level index, and `agent_07_01` is that index by design. `tests/docs/test_command_docs_sync.py` (line 58) reads `agent_07_01` as part of the active command docs, and eleven documents cite it. The defect is only the two wrong descriptions (`agent_07_08` omits `/compact`; `agent_07_09` is not `Debug, Compact`).

## Problem
Three statements describe the repository wrongly or contradict the document guide: a four-path-key claim, a stale chapter index, and a "configurable" label for code defaults.

## Reason for Change
Low: each error misleads only a reader of that paragraph, but all three are cheap to fix and the first is a leftover of a wording change already made elsewhere.

## Implementation Intent
Reword `agent_04_03` to the db_08 wording (three databases have DB-layer path keys, `eventbus.sqlite` has `db_path` in `config/eventbus.toml`); correct the two table descriptions in `agent_07_01` (`agent_07_08` is Context, Compact, Plan and `agent_07_09` is Debug) and keep the table; state in `agent_11_01` that the circuit breaker values are defaults of `EmbeddingClientConfig` that the Agent does not override, without repeating the numbers. The adversarial check withdrew the proposal to delete the index: a test reads the file and eleven documents cite it.

## Requirements
- `REQ-001`: the three sentences state the current behavior and the `agent_07_01` table still exists with correct descriptions.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | Modify line 38. | It says all four platform databases have DB-layer path keys. | `REQ-001`, `AC-1` | Line 38; `db_08` line 33 (checked in Step 3) | N/A: documentation | Verified |
| `docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md` | Modify the table rows for `agent_07_08` and `agent_07_09` (lines 38 and 39); implementation finding: no change needed (see Assumptions). | `/compact` is documented in `agent_07_08` and `agent_07_09` documents only `/debug`. | `REQ-001`, `AC-1` | Lines 38-39 and the table rows of the two chapters (checked in Step 3) | N/A: documentation | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify the Degraded mode bullet (line 93). | It says the threshold can be configured in `embedding_client.py`, but `factory.py` passes only url, timeout, and local_only. | `REQ-001`, `AC-1` | Line 93; `scripts/agent/factory.py` lines 232-237 (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/41_db/db_08_active_databases.md` | Owner of the platform database wording. | `REQ-001` |
| `tests/docs/test_command_docs_sync.py` | Reads `agent_07_01`; the file must stay. | `REQ-001` |
| `scripts/agent/memory/embedding_client.py` | `EmbeddingClientConfig` defaults. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the three statements are corrected; `uv run pytest tests/docs/test_command_docs_sync.py -q`, `uv run python tools/check_docs_structure.py "docs/23_agent/*.md"`, `uv run python tools/check_docs_consistency.py --domain agent`, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `REQ-001`: documentation checks and the cited test run.

## Documentation Impact
- Three Agent chapters (`REQ-001`).

## Assumptions
- Which chapter documents which slash command is read from the chapter tables at edit time.
- No document outside `docs/23_agent/` needs to change.
- Implementation-time finding (checked against the chapters before the edit): both `agent_07_01` descriptions were already accurate. `agent_07_09` has a `Compact Category` section, and `agent_07_08` lists `/compact` in its Context table. The adversarial narrowing of Finding 2 therefore did not hold, so the `agent_07_01` row is left unchanged and no edit is made to that file; the `agent_07_01` target row and Step 1 item for it are closed as `no change needed`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the `agent_07_01` descriptions should list individual commands. | No owner statement. | Use topic names only, as the current table does. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | Modify | Low | N/A | N/A | none |
| `docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md` | Modify | Low | N/A | N/A | none |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low | N/A | N/A | none |

## Design
- Decision: three minimal rewordings. Rejected: deleting the `agent_07_01` index.
- Path A: three documentation files (checked in Step 3).
- Consumer scan: the command-docs sync test reads `agent_07_01` (checked in Step 3).

## Implementation steps
1. **Phase 1: Text**
   - [ ] Update the platform database sentence in `agent_04_03` (`REQ-001`; `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`).
   - [ ] Update the two table descriptions in `agent_07_01` (`REQ-001`; `docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md`).
   - [ ] Update the Degraded mode bullet in `agent_11_01` (`REQ-001`; `docs/23_agent/agent_11_01_memory-overview-and-modes.md`).
2. **Phase 2: Verification**
   - [ ] Run the checks in Validation plan and `uv run python tools/run_validation_gates.py`; no deploy step (documentation only; `REQ-001`; `docs/23_agent/agent_11_01_memory-overview-and-modes.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| the edited documents | Documentation checks | `uv run pytest tests/docs/test_command_docs_sync.py -q`, `uv run python tools/check_docs_structure.py "docs/23_agent/*.md"`, `uv run python tools/check_docs_consistency.py --domain agent` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: a description in `agent_07_01` is wrong again → **Mitigation**: derive it from the chapter tables at edit time.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the three chapters | Completed | — | 20261224-140201 |  |
| 2 | Verify | Completed | — | — | gates 18 Pass, full suite no new failure |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-140113_01_docs_23_agent_agent_04_03_state-and-persistence-platform-databases.md.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261224-140113_02_docs_23_agent_agent_07_01_cli-and-commands-cli-reference.md.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261224-140113_03_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-132612_agentdoc001_agent-docs-three-corrections.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-134743
- **Evidence revision**: 2fc9bff331e0dbc2c699a908e084aa5f91771b7d
- **Related target files**: {paths} — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (adversarially re-verified) | `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | 1 | AC-1 | N/A: documentation only | Verified |
| REQ-001 | Issue Required Changes (adversarially re-verified) | `docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md` | 1 | AC-1 | N/A: documentation only | Verified |
| REQ-001 | Issue Required Changes (adversarially re-verified) | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 1, 2 | AC-1 | N/A: documentation only | Verified |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-140113 -->
