## Goal
`REQ-001`, `REQ-002`, `REQ-003`: give the three duplicated check-services harness functions one shared home, make `tests/agent/test_startup_severity_classification.py` the only owner of `TestCheckServicesSeverityClassification`, and delete the 16 duplicate tests from `tests/agent/test_startup.py` without losing a severity assertion.

## Scope
**Release unit**: harness-move

## Assumptions
- Overlap judgment (Plan Assumptions): compatible overlaps with the startuprev002, startuprev007 and startuprev009 Plans on `tests/agent/test_startup.py` (they edit other regions: wrapper call sites, one `AgentContext()` call, header comments); whichever lands second rebases the import block. Cite statements, not line numbers.
- Plan Step 2/3 evidence, to be re-checked before deleting: an AST comparison of both `TestCheckServicesSeverityClassification` classes found 16 methods in `tests/agent/test_startup.py`, every one with a same-named method and an identical body in the severity file (which also holds four more). Re-run the comparison (see Method 1) and stop if any body differs.
- The remaining classes of `tests/agent/test_startup.py` (`TestRagConsistencySeverityStartup`, `TestCheckServicesFatalErrorMessageWithRemediation`) use the harness and never reference the value 1024, so the severity file's default of 768 on both dimension sides is safe.
- Released together: after the helper exists, deleting local copies in one file but not the other breaks that file; all three files change in one commit.
- A new `tests/agent/_startup_check_harness.py` holds no `test_` function; whether a taxonomy or naming checker flags it is Plan UNK-01, checked by `tools/run_validation_gates.py`.

## Design decisions
- The shared helper is a private underscore module beside `tests/agent/_config_test_defaults.py` (the precedent), imported as `tests.agent._startup_check_harness`.
- The severity file's harness versions are the survivors (they accept `memory_embed_dim` and `embedding_dims`).

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (importing one test module from the other; `tests/conftest.py`).

## Implementation
### Target file
`tests/agent/_startup_check_harness.py` (new)

### Procedure
Create the helper module, then repoint the two test files. Record node ids first so the deletion can be proved lossless.

### Method
1. Baseline: `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_severity_classification.py --collect-only -q` to a scratch file (expected: 33 test nodes in `test_startup.py` and 20 in the severity file). Re-run the body comparison of the two same-named classes (for example with `ast`, comparing method bodies without docstrings) and confirm 16 identical, none different, none only in `test_startup.py`.
2. Create `tests/agent/_startup_check_harness.py` with a module docstring (shared harness for the startup check-services tests), `from __future__ import annotations`, the imports the three functions need (`ExitStack` from `contextlib`; `AsyncMock`, `MagicMock`, `patch` from `unittest.mock`; `HealthCheckResult`, `StartupValidationResult` from `agent.shared.health_models`; `StartupOrchestrator` from `agent.startup`), and the three functions `_make_startup_ctx`, `_run_check_services`, `_run_check_config` copied verbatim from `tests/agent/test_startup_severity_classification.py` (`_make_startup_ctx(*, memory_embed_dim=768)`, `_run_check_services(ctx, *, embedding_dims=None, stage="services", **overrides)`, `_run_check_config(ctx, **overrides)`), keeping the function-local `StartupValidationPipeline` import.
3. In `tests/agent/test_startup_severity_classification.py` delete the three local function definitions and add `from tests.agent._startup_check_harness import _make_startup_ctx, _run_check_config, _run_check_services` (same import form as `from tests.agent._config_test_defaults import ...` in `test_startup.py`); remove imports left unused (`ExitStack`, `patch`, `StartupOrchestrator`, `HealthCheckResult` ... as ruff reports).
4. In `tests/agent/test_startup.py` delete the section comment block that introduces the severity harness together with the three local functions, and delete the class `TestCheckServicesSeverityClassification` (the whole class body up to `TestRagConsistencySeverityStartup`); add the same helper import; remove imports left unused (ruff F401).
5. Compare: collect node ids again; the removed ids must be exactly the 16 `TestCheckServicesSeverityClassification` nodes of `tests/agent/test_startup.py`, each present in the severity file; run both files.

### Details
- Keep `TestRagConsistencySeverityStartup`, `TestStartupMemoryFailures`, `TestBuildAgentConfigErrorPath`, `TestCheckServicesFatalErrorMessageWithRemediation` and every other class in `tests/agent/test_startup.py` untouched.
- Keep the severity file's module docstring, including its cross-reference to `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`.
- Do not touch production code.

### Companion test files
- `tests/agent/test_startup_severity_classification.py`
  - Procedure: Method 3: delete the three local harness functions, import them from the helper, remove unused imports; keep the class and its 20 tests unchanged.
  - Validation: `uv run pytest tests/agent/test_startup_severity_classification.py` passes with 20 nodes.
- `tests/agent/test_startup.py`
  - Procedure: Method 4: delete the duplicate class and the local harness (with its introducing comment), import the shared helper, remove unused imports.
  - Validation: `uv run pytest tests/agent/test_startup.py` passes with 17 nodes (33 minus the 16 removed).

## Compatibility considerations
Test-only change. The 16 removed node ids have identical surviving ones in the severity file; the only behavioral difference is the harness default dimension (1024 versus 768) for the remaining classes, which no test depends on.

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit; the three files revert together.

## Validation plan
`uv run pytest tests/agent/test_startup.py tests/agent/test_startup_severity_classification.py -v` before (baseline) and after, plus `--collect-only -q` comparison; `uv run ruff check tests/agent && uv run ruff format --check tests/agent`; `rg "^(async )?def (_make_startup_ctx|_run_check_services|_run_check_config)" tests/agent` matches only the helper; `rg "class TestCheckServicesSeverityClassification" tests` matches one file; `uv run python tools/run_validation_gates.py` (UNK-01).

## Completion criteria
- One definition of each harness function (the helper), imported by both test files.
- `TestCheckServicesSeverityClassification` exists only in the severity file; the removed node ids are exactly the 16 duplicates; 17 + 20 nodes pass.
- No unused import remains; the gates pass.

## Out of Scope
Production code, the other classes of `tests/agent/test_startup.py`, the severity file's mock design, the wrapper-removal and prompt-merge edits of other Plans.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record baseline node ids, re-run the body comparison, create `tests/agent/_startup_check_harness.py` (Method 1-2) | Completed | — | — | REQ-002 baseline confirmed at HEAD: 33 nodes in test_startup.py, 20 in the severity file. AST body comparison (docstrings stripped): all 16 methods identical, none different, none only in test_startup.py; the Assumption holds. Helper created verbatim from the severity-file versions with the function-local StartupValidationPipeline import kept. Finding, scan criterion does not hold at HEAD: the Method-1 validation scan 'matches only the helper' also matches tests/agent/test_startup_validation.py (a differently shaped _run_check_services/_run_check_config pair, rag_service-based signature) and tests/agent/test_startup_memory_failures.py (near-duplicate copies, 4-patched-check variant); both files are outside this Plan's target rows and were not changed, so the scan result is three homes, not one, for the same names. |
| 2 | Repoint the companion `tests/agent/test_startup_severity_classification.py` and `tests/agent/test_startup.py`, deleting the duplicate class and local copies (Method 3-4) | Completed | — | — | REQ-001, REQ-002, REQ-003 Method 3-4 applied: the three local definitions and the introducing comment block deleted from both files, the helper import added in the same tests.agent import form as the _config_test_defaults precedent, unused imports removed as ruff reported (21 F401 across the three files). Execution failure recorded: the first repoint script dropped the whole severity class; it was reverted with git checkout on the single path and redone, the final state verified with 20 test defs present. The isort blank-line form of the new import block required one additional ruff --fix pass. |
| 3 | Compare node ids, run both files, ruff and the gates (Method 5) | Completed | — | — | node ids: the removed ids are exactly the 16 TestCheckServicesSeverityClassification duplicates of test_startup.py, each present in the severity file; 17 + 20 nodes pass. ruff and format check clean; both Method scans hold for the two target files (the cross-file name matches are the finding recorded in Step 1). Gates pass, closing UNK-01: the taxonomy gate accepts the underscore helper module with no test function. Full filtered suite green: 19,718 passed, 1 skipped. |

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
- **Requirement ID**: `REQ-001` (one severity class), `REQ-002` (one harness), `REQ-003` (remaining tests keep passing)
- **Source issue**: issues/20261214-092817_startuprev011_dedup-startup-severity-tests.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-175340_startuprev011_dedup-startup-severity-tests.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-192833
- **Related target files**: `tests/agent/_startup_check_harness.py`, `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_startup.py`
