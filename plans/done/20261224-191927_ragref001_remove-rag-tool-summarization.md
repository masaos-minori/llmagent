## Goal
- The RAG LLM client carries only the query-time calls production makes.

## Priority
Low

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: Agent history compaction; MQE, rerank, refiner, and embedding behavior.
- **Dependencies**: N/A: none

## Background
`scripts/rag/llm_client.py` still defines tool-result summarization and cached URL helpers.

## Problem
`summarize_tool_result`, `_get_cached_llm_url`, `_get_cached_embed_url`, and `_SUMMARIZE_*` have no production caller.

## Reason for Change
The owner asked to delete unneeded and backward-compatibility-only code and to merge small files.

## Implementation Intent
Delete them with their tests and documentation.

## Requirements
- `REQ-001`: The unused functions, method, caches, and prompt constants are gone.
- `REQ-002`: Tests and documents no longer name them.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/llm_client.py` | Delete summarization and cached URL helpers | No caller | REQ-001 | `async def summarize_tool_result`, `_get_cached_llm_url` (checked in Step 3) | `tests/rag/test_rag_url_cache.py` | Verified |
| `scripts/rag/llm_prompts.py` | Delete `_SUMMARIZE_*` constants | Only the removed method uses them | REQ-001 | `_SUMMARIZE_` constants (checked in Step 3) | N/A | Verified |
| `scripts/rag/pipeline.py` | Modify the module docstring | It lists `summarize_tool_result` | REQ-001 | docstring line `rag/llm_client.py      — RagLLM, get_embedding, summarize_tool_result` (checked in Step 3) | N/A | Verified |
| `tests/rag/test_rag_url_cache.py` | Delete the test module for removed helpers | It tests only the cached URL helpers | REQ-002 | imports `_get_cached_llm_url` (checked in Step 3) | `itself` | Verified |
| `tests/agent/test_tool_runner.py` | Modify tests of removed or moved names | It patches the removed function | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` | Modify the affected statements | It describes summarization | REQ-002 | text names a removed or moved item (checked in Step 3) | N/A | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` | Summarization statement | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n 'summarize_tool_result|_get_cached_(llm|embed)_url|_SUMMARIZE' scripts` finds nothing.
- `AC-2` (`REQ-002`): RAG and tool runner tests pass.

## Tests
- `REQ-001`: Remaining `RagLLM` tests.
- `REQ-002`: The tool runner tests keep asserting truncation without summarization.

## Documentation Impact
Update `rag_03_06`.

## Assumptions
- No consumer outside this repository uses the removed or moved names.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/llm_client.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/llm_prompts.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/pipeline.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `tests/rag/test_rag_url_cache.py` | Delete | Low | N/A | N/A | None |
| `tests/agent/test_tool_runner.py` | Modify | Low | N/A | N/A | None |
| `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` | Modify | Low | N/A | N/A | None |

## Design
`rg` over `scripts/` finds the names only in `llm_client.py`, `llm_prompts.py`, and docstrings of `pipeline.py`.

## Implementation steps
1. **Phase 1: Production**
   - [ ] Delete summarization and cached URL helpers (`scripts/rag/llm_client.py`; REQ-001)
   - [ ] Delete `_SUMMARIZE_*` constants (`scripts/rag/llm_prompts.py`; REQ-001)
   - [ ] Modify the module docstring (`scripts/rag/pipeline.py`; REQ-001)
2. **Phase 2: Tests**
   - [ ] Delete the test module for removed helpers (`tests/rag/test_rag_url_cache.py`; REQ-002)
   - [ ] Modify tests of removed or moved names (`tests/agent/test_tool_runner.py`; REQ-002)
3. **Phase 3: Documents**
   - [ ] Modify the affected statements (`docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`; REQ-002)
4. **Phase 4: Deployment and verification**
   - [ ] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
**Unit**: summarize-removal | **Phases**: 1, 2 | **Reason**: tests patch the removed function

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/rag tests/agent/test_tool_runner.py -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD 323f8ae1e |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: A removed import was needed elsewhere in the module → **Mitigation**: ruff and mypy catch it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Production | Pending | — | — | |
| 2 | Tests | Pending | — | — | |
| 3 | Documents | Pending | — | — | |
| 4 | Deployment and verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-192227_01_scripts_rag_llm_client.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192227_02_scripts_rag_llm_prompts.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192227_03_scripts_rag_pipeline.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192227_04_tests_rag_test_rag_url_cache.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192227_05_tests_agent_test_tool_runner.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192227_06_docs_21_rag_rag_03_06_query_pipeline-helpers-and-cache.md.md | 3 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-191432_ragref001_remove-rag-tool-summarization.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-191927
- **Evidence revision**: 323f8ae1e8c93ec1cc4835c646ddbca96e0d64cf
- **Related target files**: `scripts/rag/llm_client.py`, `scripts/rag/llm_prompts.py`, `scripts/rag/pipeline.py`, `tests/rag/test_rag_url_cache.py`, `tests/agent/test_tool_runner.py`, `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/rag/llm_client.py` | 1 | AC-1 | `tests/rag/test_rag_url_cache.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/llm_prompts.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/pipeline.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/test_rag_url_cache.py` | 2 | AC-2 | `tests/rag/test_rag_url_cache.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_tool_runner.py` | 2 | AC-2 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` | 3 | AC-2 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-192227 -->
