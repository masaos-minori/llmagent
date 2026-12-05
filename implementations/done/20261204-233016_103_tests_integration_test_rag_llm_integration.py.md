## Goal

Carry out the frozen row 103 change on `tests/integration/test_rag_llm_integration.py` (Modify): Remove the semantic-scoring assertions while keeping the retained RAG half.

## Scope
**Release unit**: single atomic cutover

Phase 8 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 103): Modify. Requirement: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-009 (test consistency with amem001's classification); REQ-011 (retained utilities unchanged). Acceptance criterion: AC-03, AC-09, AC-11.

## Assumptions

- Verified at the current source: Step 3 consumer scan: 8 measured references, of which the RAG usage is retained.
- Corrected this cycle: the count does not reproduce — 16 lines carried the retired references at master, 12 at HEAD, and all of them are inside TC-C03. The "semantic-scoring assertions" wording does not reproduce either: no case in this file uses the scoring module; the retired shape in TC-C03 is the JSONL store mock, the retired entry DTO, and the patch target naming the retired write helper. The retained RAG usage is TC-C01 and TC-C02, which never read the retired shape.
- Verified at HEAD: TC-C03 keeps its coverage through the retained tracked-fetch helper (`scripts/agent/memory/ingestion.py:222-234`), which is where `stat_embed_skip` is recorded, so the case is rewritten rather than removed: the constructor is the current one (no `jsonl`), the retired entry DTO and the patch target naming the retired write helper are dropped, and the assertion keeps the failure result plus the stat. The `patch` import was dropped with the patch target.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/integration/test_rag_llm_integration.py`

### Procedure
- Remove the semantic-scoring assertions while keeping the retained RAG half.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: 8 measured references, of which the RAG usage is retained.
- Related Tests (frozen row 103): `tests/integration/test_rag_llm_integration.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/integration/test_rag_llm_integration.py -q`.
- `uv run pytest tests/db/test_db_store_impl.py tests/db/test_db_maintenance.py tests/db/test_session_consistency.py tests/db/test_recovery_drill.py tests/integration/test_session_sqlite.py tests/integration/test_session_recovery.py`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/integration/test_rag_llm_integration.py` contains no reference to the retired names this row is responsible for, and AC-03, AC-09, AC-11 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The Retain-classified tests listed in the plan's Tests section and the generated documentation block.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-171412 | 20261205-171412 |  the count does not reproduce (16 at master, 12 at HEAD, all inside TC-C03) and the semantic-scoring wording does not reproduce - no case here uses the scoring module. TC-C03 is rewritten on the retained tracked-fetch helper, keeping the failure-result and stat assertions; the JSONL store mock, the retired entry DTO, the patch target naming the retired write helper and the patch import are dropped |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-171412 | 20261205-171412 |  no separate companion test - this file is its own companion (frozen row 103) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-171412 | 20261205-171412 | tests/integration/test_rag_llm_integration.py 10 passed; tests/integration 153 passed, 1 skipped. Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-171412 | 20261205-171412 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-009 (test consistency with amem001's classification); REQ-011 (retained utilities unchanged)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/integration/test_rag_llm_integration.py`
