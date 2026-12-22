# Implementation procedure: scripts/rag/ingestion/ingester.py

## Goal
- Annotate `ingest_all`'s `on_ingest_complete` parameter as `Callable[[], None] | None = None` and add `Callable` to the existing `collections.abc` import, with no behavior change (REQ-001, AC-1).

## Scope
**Release unit**: N/A: no release unit (Plan Release units; Phase 1)

## Assumptions
- Evidence freshness judgment: `check_evidence_freshness.py` reported 10 citations `unchanged`, 1 changed file `rules/coding.md` whose diff at the batch revision is only the added Store-connections table row (verified with `git diff bca66ea45e6a HEAD -- rules/coding.md`); the typing-conventions claim this Plan cites is untouched. Anchors re-read directly: `scripts/rag/ingestion/ingester.py:19` (`from collections.abc import Sequence`), `:243-246` (`ingest_all` with `on_ingest_complete=None` unannotated while `force: bool = False` and `capacity: RevalidationTracker | None = None` are annotated), `scripts/rag/ingestion/document_manager.py:134-135` (`check_consistency(..., on_ingest_complete: Callable[[], None] | None = None)`), `:144` (`self._invoke_callback(on_ingest_complete)` — the no-argument call shape).
- Cross-plan overlap judgment (`check_plan_target_overlaps.py`, Plan Assumptions): `ingester.py` is shared with the already-procedured ingestrev002 and ingestrev004 Plans; compatible — those Plans touch the partial-failure branch and add a pre-check branch/counters, this Plan touches only the `ingest_all` signature line and the import line. Land this annotation edit after (or independently of) the 002/004 documents in the implementation pass; line anchors shift with those additions, so locate the parameter and import by content, not by line number.
- Size gate: the Plan measures 2108 B headroom for the base file; this Plan adds no line (annotation on the existing parameter line; `Callable` joins the existing import line) — the 002/004 additions are those Plans' responsibility under the same gate.

## Design decisions
- Annotation form `Callable[[], None] | None = None` is fixed by evidence: the sibling `check_consistency` already uses exactly this form (`document_manager.py:134-135`) and the callback is invoked with no arguments (`_invoke_callback`). No callback protocol type is introduced (Plan Out-of-Scope).
- Import addition: `from collections.abc import Callable, Sequence` (alphabetical, same import line) — no new import statement, per the Issue's annotations-and-imports-only constraint.

## Alternatives considered
- `Callable[..., None]` or a `Protocol`: rejected — the evidence pins the exact zero-argument shape; widening would under-describe the contract the sibling already states.

## Implementation
### Target file
`scripts/rag/ingestion/ingester.py`

### Procedure
- Extend the `collections.abc` import line (`:19`): `from collections.abc import Callable, Sequence`.
- Annotate the parameter (`:246`): `on_ingest_complete: Callable[[], None] | None = None,` — keyword position and default unchanged. No other parameter, line, or branch is touched.

### Method
- Two-line annotation edit; mypy is the gate (no pytest requirement beyond the Plan's regression insurance run recorded in the row 2 document's Validation plan).

### Details
- `ingest_all` callers are the module's CLI entry (`:705` area) and tests; the annotation constrains nothing that currently violates it (mypy baseline clean at the plan cycle).

### Companion test files
- None: the row's Related Tests entry is none (mypy gate; Issue Testing Expectations: no pytest). The Plan's regression insurance run uses a Reference File kept green unmodified (see Compatibility considerations).

## Compatibility considerations
- Land alongside the ingestrev002 (enum member in the partial-failure branch) and ingestrev004 (pre-check branch, counters) documents for this module without touching their regions; the annotation line is disjoint from all their edit sites.
- The insurance pin `tests/rag/ingestion/test_rag_ingester_callback.py:83` (`test_ingest_all_calls_on_ingest_complete`) must stay green unmodified (AC-2).

## Security considerations
- N/A: type annotations only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` (AC-1, Plan Validation plan).
- Regression insurance run (Plan Tests assumption): `uv run pytest tests/rag/ingestion/test_file_routing.py tests/rag/ingestion/test_rag_ingester_callback.py` (AC-2) — the command also covers the sibling document's file.
- `uv run python tools/run_validation_gates.py`; `uv run lint-imports` (Plan Phase 2). diff-cover: N/A (Plan Design: no new executable branch).

## Completion criteria
- AC-1: mypy stays clean with the annotation added; AC-2: the callback-shape pin passes unmodified.

## Out of Scope
- The `file_routing.py` annotation and import alignment (row 2 document); any other parameter or module annotation.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `Callable` import and the parameter annotation | Completed | 20261223-082604 | 20261223-082604 | Callable import joined the existing collections.abc line; on_ingest_complete annotated as `Callable[[], None] \| None`, located by content after the 002/004 additions. |
| 2 | Run the mypy gate, lint-imports, and the insurance pytest | Completed | 20261223-082604 | 20261223-082604 | mypy scripts/tests/eventbus/tools clean (706 files); insurance pytest 15 passed; lint-imports 10 kept; module size 32621 B under the gate. |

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
- **Requirement ID**: `REQ-001` (annotate `on_ingest_complete`)
- **Source issue**: `issues/done/20261221-043854_ingestrev005_seam-annotation-drift.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-182925_ingestrev005_seam-annotation-drift.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-210328
- **Related target files**: `scripts/rag/ingestion/ingester.py`
