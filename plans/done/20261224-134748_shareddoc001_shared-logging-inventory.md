## Goal
- Replace the dated counts and non-agent file examples of the logging inventory by a current-state Logger-side list, the classification rule, and the method.

## Priority
Low

## Scope
- **In-Scope**: The Inventory bullet and the `No root handler` reference in `shared_03_01`, and one reference in `agent_10_01`.
- **Out-of-Scope**: The decision bullets, an ADR for the logging decision, and any code change.
- **Dependencies**: N/A: none.


## Background
- `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` line 87 (`Inventory`): `measured 2026-12-24 at HEAD cde5d1ad... by AST classification of every scripts/**/*.py file`, then `scripts/agent/`: 168 modules, 12 import `shared.logger` (twelve files named), 76 call `logging.getLogger` only, 80 use neither, 0 receive a logger by injection, followed by the `scripts/mcp_servers/` counts.
- Re-measured at the current HEAD for this issue with an AST count over `scripts/agent/**/*.py` (ad hoc script, Derived): 168 modules, 12, 76 (plus 1 that does both), 80; the numbers still match, so the finding is about durability, not accuracy.
- `docs/23_agent/agent_00_document-guide.md` and the Agent chapters state that mechanically derivable facts are pointed to, not transcribed, and that implementation-diff memos are not kept; the same rule applies to this inventory.
- The section records the logging-port decision in a shared document instead of an ADR and says so (`no governed decision target for logging exists in config/adr_authority.toml today`).
- Adversarial verification (2026-12-24, issue-to-plan): the first version overreached. The Inventory is referenced twice as the source of the Logger-side module list: the `No root handler` bullet of the same section (`the startup and runtime modules in the inventory below`) and `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` line 56 (`the other Logger-side modules in the recorded inventory`), which tells operators where diagnostics land. Deleting the whole bullet would leave both references dangling and remove operator-relevant information.
- The part that goes stale silently is the date, the HEAD hash, and the counts (168, 76, 80, 36, 20, 28), plus the example lists for packages other than `agent/`. The twelve `agent/` modules that import `shared.logger` are the operator-relevant part and are small enough to keep as a statement of the current contract.
- The bullet already states `The numbers are a dated measurement, not figures a tool maintains`, so the owner knowingly accepted the snapshot; this issue is a Low improvement, not a defect.

## Problem
A dated, hash-pinned inventory of file names and counts is a snapshot of the code; it needs an update on every module change and is wrong silently after that.

## Reason for Change
Low: nothing is wrong today.

## Implementation Intent
Rewrite the Inventory bullet as a current-state statement: the twelve agent modules that use the `Logger` port (re-measured at edit time), the rule (imports `shared.logger` means Logger side), and the AST method; drop the date, HEAD hash, counts, and non-agent examples; update the two references (`the inventory below` and `the recorded inventory`) to name the list. The adversarial check withdrew the plan to delete the bullet because both references and operator guidance depend on it.

## Requirements
- `REQ-001`: no measurement date, hash, or count remains, the Logger-side list and the classification rule remain, and both references resolve.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | Modify the Inventory bullet (line 87) and the `inventory below` wording (line 83). | The bullet is a dated snapshot with counts that go stale. | `REQ-001`, `AC-1` | Lines 83 and 87; re-measurement matches the counts (checked in Step 3) | N/A: documentation | Verified |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify the sentence at line 56 that cites `the recorded inventory`. | It must name the list instead of the inventory. | `REQ-001`, `AC-1` | Line 56 (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/logger.py` | The `Logger` port. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the bullet has no date, hash, or count; both references resolve; `uv run python tools/check_docs_structure.py "docs/40_shared/*.md"`, `uv run python tools/check_docs_consistency.py --domain shared`, `uv run python tools/check_docs_consistency.py --domain agent`, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `REQ-001`: documentation checks only.

## Documentation Impact
- Two documents (`REQ-001`).

## Assumptions
- The twelve Logger-side agent modules are re-measured at edit time with an AST scan of `scripts/agent/**/*.py` (12 at plan time).
- The decision bullets stay unchanged.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner wants the logging decision recorded as an ADR. | No owner statement. | Out of scope; the Plan only changes the inventory wording. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | Modify | Low | N/A | N/A | none |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify | Low | N/A | N/A | none |

## Design
- Decision: keep the operator-relevant list, drop the stale parts. Rejected: deleting the bullet.
- Path A: two documentation files (checked in Step 3).
- Consumer scan: the two references named above (checked in Step 3).

## Implementation steps
1. **Phase 1: Text**
   - [ ] Update the Inventory bullet and the `inventory below` wording in `shared_03_01` (`REQ-001`; `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`).
   - [ ] Update the `recorded inventory` reference in `agent_10_01` (`REQ-001`; `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`).
2. **Phase 2: Verification**
   - [ ] Run the checks in Validation plan and `uv run python tools/run_validation_gates.py`; no deploy step (documentation only; `REQ-001`; `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| the edited documents | Documentation checks | `uv run python tools/check_docs_structure.py "docs/40_shared/*.md"`, `uv run python tools/check_docs_consistency.py --domain shared`, `uv run python tools/check_docs_consistency.py --domain agent` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: the Logger-side list drifts later → **Mitigation**: the bullet states the rule and the method so that a reader can reproduce it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the inventory bullet and the two references | Completed | — | 20261224-140022 |  |
| 2 | Verify | Completed | — | — | gates 18 Pass, full suite no new failure |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-140010_01_docs_40_shared_shared_03_01_runtime_and_execution-config-and-logging.md.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261224-140010_02_docs_23_agent_agent_10_01_operations-and-observability-startup-and-health.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-134342_shareddoc001_shared-logging-inventory.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-134748
- **Evidence revision**: 2fc9bff331e0dbc2c699a908e084aa5f91771b7d
- **Related target files**: {paths} — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (adversarially re-verified) | `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | 1 | AC-1 | N/A: documentation only | Verified |
| REQ-001 | Issue Required Changes (adversarially re-verified) | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | 1, 2 | AC-1 | N/A: documentation only | Verified |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-140010 -->
