# Register the documented-versus-implemented dimension check as a Known Issue

## Goal

Record the decision and the mismatch it resolves in the Known Issues ledger as a `document-code-mismatch` entry with
the implementation as its Recommended Action, which is what `REQ-007` requires of this document.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Add one `#### AGENT-001` (new) entry to Part 1 Active Items, before `#### MCP-003`
  (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:92-94`).

Out of scope: the documents whose wording the entry describes (Procedures 11-15) and the implementation itself. See Out
of Scope.

## Assumptions

- Part 1 entries carry exactly 17 fields and follow the group ordering "RAG-*, DESIGN-*, AGENT-*, MCP-*, DEPLOY-*,
  EVENTBUS-*, SHARED-*, CI-*" with ascending numbers
  (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:49-51, 92`) (Explicit in document).
- Status values are `open`, `investigating`, `deferred`, and a resolved item is removed from the active inventory rather
  than kept with a closed-out status (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:53-60`).
- No `AGENT-*` entry exists yet, so the new entry opens the group with number 001.

## Design decisions

- Status `investigating`: the investigation is complete and the decision is recorded in the Plan, while the resolution
  (the deployed check and key) is pending the deploy step, so `open` would understate the work already done and no
  "resolved" value exists.
- `Target` is `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`, the document whose claim
  the implementation makes true. A non-ADR target keeps
  `tools/check_known_deviation_sync.py` failure mode 3 (an ADR-targeted entry must be cited in that ADR) out of play.

## Alternatives considered

- Do not add the entry because the implementation lands in the same pass: rejected. The ledger records the production
  state, and the deployed `config/agent.toml` and `scripts/` under `/opt/llm/` lag the repository until the Plan's
  deploy step runs (Plan Implementation steps `plans/20261209-201423_test002_embedding-dimension-pins.md:341`), so the
  mismatch is live in production until that step lands.
- Register it as `design-gap` under "Unused Features": rejected. The key is read by production code once Procedure 7
  lands, and the recorded problem is a document claiming an unimplemented check, which is the
  `document-code-mismatch` type.

## Implementation

### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure

1. Insert the entry between the ordering-convention sentence (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:92`)
   and `#### MCP-003` (`:94`).
2. Run the governance checkers (`rules/tool-gates.md`).

### Method

One added entry, 17 fields. No existing entry changes.

### Details

After (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:93`):

```
#### AGENT-001

- **ID:** AGENT-001
- **Title:** the startup document states that embedding dimension mismatches abort startup while no check records that outcome and no Memory-side dimension key exists
- **Status**: investigating
- **Severity:** Medium
- **Area:** Agent
- **Type:** document-code-mismatch
- **Source:** `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` Key Constraints and `tests/agent/test_startup_memory_failures.py`
- **Owner:** Repository owner
- **First Found:** test002 adversarial validation of the embedding-dimension pins
- **Target:** `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`
- **Related:** `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `docs/21_rag/rag_05_01-configuration-reference.md`, `tests/agent/test_startup_memory_failures.py`
- **Summary:** The startup document states that embedding dimension mismatches are treated as startup failures, and two pins assert that behavior, but no startup check reads an embedding dimension and `config/agent.toml` carries no Memory-side dimension key.
- **Current Description:** The documented constraint describes a check the validation pipeline does not record. The only dimension record in the repository is the DB-side store constant `scripts/db/store_protocols.py::get_embedding_dims()`, which no configuration file can express.
- **Observed Implementation:** `scripts/agent/startup_validation.py` records `readiness`, `mcp_tool_discovery`, `rag_consistency`, `mcp_auth`, `component_mandatoriness` and `routing_drift` outcomes and no `embedding_dimensions` outcome; the two pins carry `@pytest.mark.skip(reason="Feature not implemented: memory_embed_dim validation")`.
- **Impact:** a deployment configured for a dimension the stores do not use is not stopped at startup, and the two pins report as skipped while the documented protection does not exist.
- **Recommended Action:** implement the Memory-side key, the `DbConfig` dimension populated from the store constant, and the `embedding_dimensions` startup check, then un-skip the two pins and record the runtime-stage exception in `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`; the decision is recorded in `plans/20261209-201423_test002_embedding-dimension-pins.md`.
- **Resolution Target:** the check, the key, and the un-skipped pins are deployed under `/opt/llm/`, after which this entry is removed from the active inventory at the quarterly review
```

## Compatibility considerations

- Runs after Procedures 1-10 in the Plan's phase order (Phase 4): the entry names the implementation as its
  Recommended Action and cites the Plan that froze the decision.
- The entry's Related and Target values must resolve; `tools/check_issue_inventory_conformance.py` reports one
  pre-existing violation unrelated to this entry (`MCP-003: Related → ADR-004 unresolved`), which stays the owner's
  decision and is not fixed here.
- Inserting the entry shifts every later line of the document down by 20, and
  `tests/tools/test_check_docs_consistency_checks.py` pins a governance_03 line number in
  `_PROTECTED_DOCS_LINES` (the historical-record exemption sample at `:194-199`); the pinned line 151 becomes 171 and
  that test fails until the number is updated (implementation finding; not a Plan target row, so the change is
  recorded here).

## Security considerations

N/A: the entry records a documentation mismatch; it names no secret and no credential.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Commands: `uv run python tools/check_issue_inventory_conformance.py`,
  `uv run python tools/check_known_deviation_sync.py`, `uv run python tools/check_docs_structure.py`,
  `uv run python tools/detect_stale_references.py implementations/20261210-145958_16_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md`.
- Conformance reading: the run reports no violation naming `AGENT-001`; the pre-existing `MCP-003` finding is
  unchanged by this entry.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- Part 1 carries the `AGENT-001` entry with 17 conforming fields, Area `Agent`, Type `document-code-mismatch`, and the
  implementation as its Recommended Action (AC-007).
- Both governance checkers report no finding naming the new entry.

## Out of Scope

- The pre-existing `MCP-003` conformance violation: owner decision, unrelated to this Plan.
- `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`,
  `docs/23_agent/agent_08_03_configuration-tools-memory.md`,
  `docs/21_rag/rag_05_01-configuration-reference.md`: Procedures 13, 12 and 15 own the wording the entry describes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the AGENT-001 entry to Part 1 Active Items | Completed | 20261210-183000 | 20261210-183000 | Runs in Phase 4, after Procedures 1-10 |
| 2 | Run the governance checkers named in Validation plan | Completed | 20261210-183000 | 20261210-183000 | Pre-existing MCP-003 finding is not in scope |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | |

## Traceability

- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-007`
- **Source issue**: `issues/20261209-180644_test002_embedding-dimension-pins.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261209-201423_test002_embedding-dimension-pins.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: `20261210-145958`
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
