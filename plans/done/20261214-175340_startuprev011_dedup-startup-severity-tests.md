## Goal
- Make `tests/agent/test_startup_severity_classification.py` the only owner of `TestCheckServicesSeverityClassification` and give the three duplicated check-services harness functions (`_make_startup_ctx`, `_run_check_services`, `_run_check_config`) one shared home, without losing a severity assertion.

## Priority
Low

## Scope
- **In-Scope**: deleting the duplicate class `TestCheckServicesSeverityClassification` (`tests/agent/test_startup.py:176-456`); moving the harness into one shared test helper module and importing it from both test files; removing imports left unused by the deletion.
- **Out-of-Scope**: any production-code change; the classes of `tests/agent/test_startup.py` unrelated to severity classification (`TestRagConsistencySeverityStartup`, `TestStartupMemoryFailures`, `TestBuildAgentConfigErrorPath`, `TestCheckServicesFatalErrorMessageWithRemediation`, ...); the mock design of the severity file beyond harness consolidation; the `_setup_prompt` and `_report_readiness` edits of the wrapper-removal Plan (startuprev002).
- **Dependencies**: The Issue's only dependency is the dead-validation Plan (startuprev004), which moves a logger and needs no coupling (these tests patch `agent.startup_validation` names, not its logger). Compatible overlap with the startuprev002 and startuprev009 Plans on `tests/agent/test_startup.py` (different regions); no ordering required.

## Background
`tests/agent/test_startup_severity_classification.py` is the behavior-lock cross-reference for the severity-mapping table of `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`. `tests/agent/test_startup.py` independently grew a class with the same name plus its own harness.

## Problem
Confirmed in Step 3 by an AST comparison of both classes (scratch script, bodies compared without docstrings): the class in `tests/agent/test_startup.py` has 16 test methods and the severity file's class has 20; all 16 share a name with a severity-file method and have identical bodies; the severity file additionally holds four tests (`test_routing_safety_tiers_unexpected_failure_is_fatal`, `test_rag_consistency_fatal_when_duplicate_chunk_index`, `test_rag_consistency_warning_when_fts_gap_only`, `test_rag_consistency_unverified_warning_on_check_failure`). Step 2 corrections to the Issue: (a) there is no "unique test to move"; the whole duplicate class is redundant, so the Issue's "move distinct tests" step is vacuous; (b) the harness is triplicated, not duplicated: `_run_check_config` also exists in both files (`tests/agent/test_startup.py:169`, `tests/agent/test_startup_severity_classification.py:117`); (c) the copies already differ: the severity `_make_startup_ctx` takes `memory_embed_dim` (default 768) and its `_run_check_services` takes `embedding_dims`, while the other copy hard-codes 1024 for both sides (`:98-99`); (d) the Issue's acceptance "combined severity-test count is not lower than before" cannot hold when 16 duplicate nodes are deleted; the correct criterion is that each of the 16 removed node names maps to a survivor with an identical body (36 nodes before, 20 after). `tests/agent/test_startup.py` keeps its need for the harness: `TestRagConsistencySeverityStartup` (`:457-568`) calls `_run_check_services` six times and `TestCheckServicesFatalErrorMessageWithRemediation` calls `_make_startup_ctx` and `_run_check_config` (`:776-796`); none of those tests references the value 1024.

## Reason for Change
One authoritative severity test file and one harness keep a future severity change from being applied to only one copy.

## Implementation Intent
Create `tests/agent/_startup_check_harness.py` (beside `tests/agent/_config_test_defaults.py`) holding the severity file's harness versions (the superset); import it in both test files; delete the three local copies and the duplicate class from `tests/agent/test_startup.py`; drop imports that become unused there.

## Requirements
- `REQ-001`: `TestCheckServicesSeverityClassification` exists in exactly one file under `tests/`, `tests/agent/test_startup_severity_classification.py`; each of the 16 removed node names maps to a surviving node with an identical body.
- `REQ-002`: `_make_startup_ctx`, `_run_check_services` and `_run_check_config` are each defined exactly once under `tests/agent/`, in the shared helper, and both test files import them.
- `REQ-003`: Every other test of `tests/agent/test_startup.py` keeps passing with the shared harness (the remaining 17 nodes unchanged in outcome), and the severity file's docstring cross-reference to the docs page stays accurate.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/_startup_check_harness.py` | Create the shared harness (`_make_startup_ctx`, `_run_check_services`, `_run_check_config`) from the severity file's versions | `REQ-002` | `REQ-002` / AC-2 | Severity versions at `tests/agent/test_startup_severity_classification.py:27-117` are the superset; precedent for underscore helpers: `tests/agent/_config_test_defaults.py` (checked in Step 3) | `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_startup.py` | Verified |
| `tests/agent/test_startup_severity_classification.py` | Import the harness; delete the local copies | `REQ-002`, `REQ-003` | `REQ-002`, `REQ-003` / AC-2, AC-3 | Local copies at `:27`, `:44`, `:117`; class at `:124-479` stays (checked in Step 3) | itself | Verified |
| `tests/agent/test_startup.py` | Delete the duplicate class (`:176-456`) and the local harness (`:89-173`); import the shared harness; remove unused imports | `REQ-001`, `REQ-002`, `REQ-003` | `REQ-001`, `REQ-002`, `REQ-003` / AC-1, AC-2, AC-3 | Duplicate class `:176`; harness `:89`, `:103`, `:169`; remaining users `:469-555`, `:776-796` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/startup_validation.py` | The code under test; the harness patches its module-level names (`agent.startup_validation.*`) | `REQ-002` |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | The severity table the severity file cross-references; confirm the docstring reference | `REQ-003` |
| `tests/agent/_config_test_defaults.py` | Precedent for a shared underscore test helper and the `tests.agent.` import form | `REQ-002` |
| `tools/test_taxonomy_baseline.txt` | Holds rows for both test files; a deletion and a new helper must leave it consistent | `REQ-002` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `rg "class TestCheckServicesSeverityClassification" tests` matches one file; the before/after node-name comparison shows the 16 removed names present in the survivor.
- AC-2 (`REQ-002`): `rg "^(async )?def (_make_startup_ctx|_run_check_services|_run_check_config)" tests/agent` matches only `tests/agent/_startup_check_harness.py`.
- AC-3 (`REQ-003`): `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_severity_classification.py` passes with 17 + 20 nodes; `uv run ruff check` reports no unused import.

## Tests
- T-001 (`REQ-001`): collect node ids of both files before the change (`--collect-only -q`), keep the list, compare after: removed ids are exactly the 16 `TestCheckServicesSeverityClassification` nodes of `tests/agent/test_startup.py`.
- T-002 (`REQ-002`, `REQ-003`): both files pass; the Issue requires no further gate because production code is untouched.

## Documentation Impact
N/A: tests-only change; the severity file's docstring cross-reference to `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` is unchanged and stays accurate (REQ-003).

## Assumptions
- The severity harness (default dimension 768 on both sides) is a safe replacement for the 1024-valued copy because the remaining tests of `tests/agent/test_startup.py` never reference the value (`rg "1024"` hits only the harness lines, Step 3) and the dimension check compares the two sides for equality.
- A new `tests/agent/_startup_check_harness.py` needs no taxonomy-baseline row (it holds no `test_` function); `tools/run_validation_gates.py` confirms in the implementation phase.
- Overlap judgment (Step 8b): compatible overlaps with the startuprev002 and startuprev009 Plans on `tests/agent/test_startup.py` (they edit `_setup_prompt` and `_report_readiness` tests and header comments, this Plan deletes lines 89-456 and rewrites the import block); the deleted region is disjoint, so no ordering is required, but whichever lands second rebases the import block.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the test-taxonomy or test-module checkers flag the new helper module | The checkers run only in the implementation phase | Run `uv run python tools/run_validation_gates.py` after creating the helper; add the row it names, if any | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/_startup_check_harness.py` | Create | Low: new test helper | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/agent/test_startup_severity_classification.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup.py` | Modify | Low: 280 lines deleted, no production code | 8 | High (100% single author) | not applicable (rsynced) |

## Design
Path A direct verification (Step 3): the harness patches `agent.startup_validation.*` and drives `StartupOrchestrator._check_config()` / `_check_services()`; both test files import `agent.startup`; nothing else imports the harness. **Alternatives**: keep `_run_check_services` in the severity file and import it from `test_startup.py` (rejected: makes one test module import from another and couples the two files); put the harness in `tests/conftest.py` (rejected: the helper is only for startup validation tests and conftest is global). **Validation baseline** (Step 5): N/A: no Python target under `scripts/` or `tools/`. **Fallout**: no `scripts/` or `tools/` size, inventory or skill text is touched; a new test helper may need a baseline row (UNK-01).

## Implementation steps
1. **Phase 1: Create the shared harness**
   - [ ] Move the severity file's harness into the new helper module (`REQ-002`; `tests/agent/_startup_check_harness.py`)
2. **Phase 2: Repoint the severity file**
   - [ ] Import the harness and delete the local copies (`REQ-002`, `REQ-003`; `tests/agent/test_startup_severity_classification.py`)
3. **Phase 3: Remove the duplicate from the startup tests**
   - [ ] Record node ids first, then delete the duplicate class and the local harness, import the shared one, drop unused imports (`REQ-001`, `REQ-002`, `REQ-003`; `tests/agent/test_startup.py`)
4. **Phase 4: Validation**
   - [ ] Compare node ids, run both files and the gates; commit and push (no deployment: tests only; `REQ-001`..`REQ-003`)

### Release units
**Unit**: harness-move | **Phases**: 1, 2, 3 | **Reason**: phase 2 and phase 3 import a module that phase 1 creates, and deleting the local copies before the helper exists breaks both files, so the phases cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/test_startup.py`, `tests/agent/test_startup_severity_classification.py`, `tests/agent/_startup_check_harness.py` | Unit | `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_severity_classification.py -v` and `--collect-only -q` before and after | 17 + 20 nodes pass; removed ids map to survivors |
| Lint | Static | `uv run ruff check tests/agent && uv run ruff format --check tests/agent` | No unused import, no findings |
| Gates | Static | `uv run python tools/run_validation_gates.py` | All pass; baseline rows consistent |

## Risks
- **Risk**: A removed duplicate had an assertion the survivor lacks → **Mitigation**: The AST comparison found all 16 bodies identical; the implementation repeats the comparison before deleting
- **Risk**: The shared harness default (768) changes a remaining test in `tests/agent/test_startup.py` that depended on 1024 → **Mitigation**: Step 3 found no reference to 1024 outside the harness; the 17 remaining nodes run in phase 4
- **Risk**: Importing the harness from a private helper module trips a taxonomy or naming checker → **Mitigation**: UNK-01 and the gates run catch it; the existing `_config_test_defaults.py` is the precedent

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `tests/agent/_startup_check_harness.py` | Completed | — | 20261215-141026 | REQ-002 |
| 2 | Repoint `tests/agent/test_startup_severity_classification.py` | Completed | — | 20261215-141026 | REQ-002, REQ-003 |
| 3 | Delete the duplicate class and harness in `tests/agent/test_startup.py` | Completed | — | 20261215-141026 | REQ-001..003 |
| 4 | Compare node ids, run tests and gates | Completed | — | — | REQ-001..003 node id comparison and runs per the procedure Step 3: 16 removed duplicates exactly, 17 + 20 pass, gates green including the taxonomy gate on the new helper (UNK-01 closed), full filtered suite 19,718 passed 1 skipped |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261214-192833_01_tests_agent__startup_check_harness.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-092817_startuprev011_dedup-startup-severity-tests.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261214-175340
- **Evidence revision**: b36d524a6d3a25928db8fa73336405767b7546ef
- **Related target files**: `tests/agent/_startup_check_harness.py`, `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_startup.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Issue `Required Changes` row 3, `Acceptance Criteria` row 2; Step 2 found a third copy `_run_check_config` | `tests/agent/_startup_check_harness.py` | 1 | AC-2 | `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_startup.py` | Derived from confirmed evidence |
| REQ-002 | Issue `Required Changes` row 3, `Acceptance Criteria` row 2; Step 2 found a third copy `_run_check_config` | `tests/agent/test_startup_severity_classification.py` | 2 | AC-2, AC-3 | N/A | Derived from confirmed evidence |
| REQ-003 | Issue `Constraints` rows 1-3, `Acceptance Criteria` row 3 | `tests/agent/test_startup_severity_classification.py` | 2 | AC-2, AC-3 | N/A | Explicit in issue |
| REQ-001 | Issue `Required Changes` rows 1-2, `Acceptance Criteria` rows 1, 3; AST comparison in Step 3 | `tests/agent/test_startup.py` | 3 | AC-1, AC-2, AC-3 | N/A | Confirmed by repository evidence |
| REQ-002 | Issue `Required Changes` row 3, `Acceptance Criteria` row 2; Step 2 found a third copy `_run_check_config` | `tests/agent/test_startup.py` | 3 | AC-1, AC-2, AC-3 | N/A | Derived from confirmed evidence |
| REQ-003 | Issue `Constraints` rows 1-3, `Acceptance Criteria` row 3 | `tests/agent/test_startup.py` | 3 | AC-1, AC-2, AC-3 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261214-192833 -->
