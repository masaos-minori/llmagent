## Goal

State the dormant capacity contract in three docstrings of `scripts/rag/ingestion/ingester.py`: the deployed entry point supplies no tracker, so the refusal does not fire in a deployed run (REQ-001, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218 (implementation pass): the file changed since the evidence revision `632771286` (batches `20261218-103626`, `20261218-104852`, `20261218-110544` and remote `c16f60dca` edited other statements). Re-anchored live: `_capacity_refuses_write` at `:210-224` (docstring `:213-219` already says "A tracker that is not supplied, or a store with no recorded level, refuses nothing"), its call inside `ingest_all` at `:261` and inside `ingest_url_group` at `:342`; `ingest_all` at `:235` (signature `(force, on_ingest_complete=None, *, capacity=None)`); `_process_url_groups` at `:604` calling `self.ingest_url_group(doc_mgr, db, doc_store, url, paths, force)` at `:620` with no `capacity`; `main()` at `:631-656` calling `ingester.ingest_all(args.force)` at `:651`, `close()` in the `finally` at `:652-653`; file 27468 B (headroom 5300 B under the 32768 B gate).
- Superseded record — Re-verified 20261218 at the planning pass: the file was unchanged since the evidence revision `632771286`; anchors held: `_capacity_refuses_write` at `:199-217` (docstring already says "A tracker that is not supplied, or a store with no recorded level, refuses nothing"), its call inside `ingest_all` at `:248` and inside `ingest_url_group` at `:320`; `ingest_all` at `:224` (signature `(force, on_ingest_complete=None, *, capacity=None)`); `_process_url_groups` at `:588` calling `self.ingest_url_group(doc_mgr, db, doc_store, url, paths, force)` at `:604` with no `capacity`; `main()` at `:615-640` calling `ingester.ingest_all(args.force)` at `:635`; file 26691 B (headroom 6077 B under the 32768 B gate).
- The dormancy has two independent conditions (the plan's main finding): the deployed entry point builds no tracker, and no threshold is configured (`config/ingester.toml` keys are commented out; `scripts/rag/config_resolution.py` resolves an unsupplied key to `None`). Both are stated; approving thresholds alone would not activate the refusal.
- Landing order: after the entry-point test (seq 05, plan Phase 1) pins the current call shape green (plan Phase 2). Cross-batch: the ingestrev001 batch `20261218-101924` edits `ingest_all` for the cache lifetime, the ingestrev003 batch `20261218-104852` the `get_or_create` call, the ingestrev004 batch `20261218-110544` the `:100` expression, and the ingestrev005 batch `20261218-111732` the `:181-183` construction; this row touches only the three docstrings — different statements, any landing order (plan Assumptions: the second implementer merges docstring text).

## Design decisions
- Option B (taken, `UNK-01`): document the dormancy instead of wiring the guard; the guard, its refusal shape and its tests stay intact so a later wiring decision costs only the wiring.
- Docstring wording (REQ-001): `ingest_all` — the deployed entry point `main()` supplies no tracker, so a deployed run never refuses; `ingest_url_group` — keep the `capacity` parameter as part of the documented entry contract (`UNK-03`, taken) and state that `ingest_all` is the batch gate; `_capacity_refuses_write` — extend the existing sentence to name `main()` as the deployed caller that supplies no tracker.
- `git diff` must show docstring lines only (AC-4); no executable statement changes.

## Alternatives considered
- Option A (wire a tracker into the deployed run): rejected in this Plan (`UNK-01`) — it needs `scripts/db/` and `scripts/shared/` changes and the unapproved numeric thresholds (SHARED-006); it stays the owner's decision with an explicit approval gate.

## Implementation
### Target file
`scripts/rag/ingestion/ingester.py`

### Procedure
- Extend the `_capacity_refuses_write` docstring (`:201-208`): the deployed entry point `main()` supplies no tracker and no process records a level for the RAG store today, so the refusal is dormant in a deployed run; it honors a supplied tracker unchanged.
- Add to the `ingest_all` docstring: a deployed run reaches this method only from `main()`, which passes no `capacity`, so the batch gate never refuses there; the refusal fires only for a caller that hands a tracker.
- Add to the `ingest_url_group` docstring: `_process_url_groups` forwards no tracker because the batch entry in `ingest_all` is the gate; the parameter stays for the documented entry contract and for tests.
- Re-anchor by method name; do not touch any executable line.

### Method
- Plan Phase 2; confirm with `git diff -U0 scripts/rag/ingestion/ingester.py` that only docstring lines changed (AC-4).

### Details
- Mutation evidence for the plan Tests section: deleting the `capacity is None` short-circuit must fail an existing test that calls `ingest_all()` with no tracker; that run belongs to plan Phase 4 (the AC-5 readback records it). This row's own readback is AC-1: `rg -n "capacity=" scripts/rag` shows no production call site passing a tracker alongside the docstrings that say so.

## Compatibility considerations
- Behavior and reporting are unchanged: the refusal tests in `tests/rag/ingestion/test_rag_ingester.py` and `tests/rag/ingestion/test_ingestion_summary.py` and the invariant case in `tests/integration/test_capacity_policy_invariant.py` pass unmodified (REQ-005); `IngestionFailureReason` gains no member.
- Docstring growth stays far under the module size gate; `radon`/`vulture` baselines are unchanged (no executable change).

## Security considerations
N/A: docstring-only change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/ingester.py` | existing refusal and invariant suites | `uv run pytest tests/rag/ingestion tests/integration/test_capacity_policy_invariant.py -q` | Green, unmodified (REQ-005, AC-4) |
| Executable-line check | diff readback | `git diff -U0 scripts/rag/ingestion/ingester.py` | Docstring lines only (AC-4) |
| Readback | rg | `rg -n "capacity=" scripts/rag` | No production call site passes a tracker (AC-1) |
| Gates | Static | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py` | Green |

## Completion criteria
- The three docstrings state the two dormancy conditions and name `main()` as the tracker-free deployed caller; no executable line changed; the refusal suites pass unmodified (AC-1, AC-4).

## Out of Scope
- The owner comment (seq 02); the docs (seq 03/04); the entry-point tests (seq 05); the wiring decision (`UNK-01` Option A) and every threshold value (SHARED-006).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | implemented and validated 20261218 |
| 2 | N/A: tests owned by seq 05; refusal suites are unchanged tests | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | implemented and validated 20261218 |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation owned by seq 03/04 |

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
- **Requirement ID**: `REQ-001` (docstrings state the dormant contract); `REQ-005` (behavior unchanged)
- **Source issue**: issues/20261214-215050_ingestrev006_capacity-guard-inactive-production.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180311_ingestrev006_capacity-guard-inactive-production.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-113112
- **Related target files**: `scripts/rag/ingestion/ingester.py`
