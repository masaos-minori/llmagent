## Goal

Prove INV-23 for each store's owning reporting path: no capacity-critical store is reported as normally available (REQ-010, AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/integration/test_capacity_policy_invariant.py`.
- This row is a test target in its own right, not a companion, because no Plan row names it as its test file.

## Assumptions
- The test supplies thresholds explicitly, so it does not encode the unconfirmed numeric values (UNK-01); a test that pinned the shipped defaults would assert an unconfirmed decision.
- The reporting paths are the ones the Plan assigns: the Agent's own readiness for `session.sqlite` and `workflow.sqlite`, the health bodies for `rag.sqlite` and `mdq.sqlite`, and the report-only status for `mcp_dedup.sqlite`.
- Correction on `rag.sqlite`: no reporting path exists for it. The RAG health body is composed from `deps` plus the probe in `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py:210`, which no plan row modifies. The plan assigns this store only its writer path (`scripts/rag/ingestion/ingester.py`), so this case asserts that the path reports a refusal rather than a normal run.
- Correction on the Agent's own stores: `session.sqlite` and `workflow.sqlite` share one reporting path (`HealthChecker.is_ready()`), and no plan row constructs a tracker for the Agent process, so the level can only reach the path through the producer mapping. The two cases are per store key on one path, not two paths.
- Correction on where the level comes from: a case that hands the path a level it assigned itself proves nothing about measurement, so each case builds a real store file, measures it through `CapacityCollector.measure_store()`, and asserts the tracker reports `critical` from that measurement before asserting the path. The premise is asserted in the case, so a level produced by an integrity failure instead of by the size is visible.

## Design decisions
- One case per store path, so a failure names the path that reports availability for a critical store, which is what the ADR index row cites as evidence.
- The dedup case asserts the report-only path cannot pair a critical level with a claim of normal availability; it does not assert gating, since D-6 keeps dedup report-only.
- Each case asserts both ends of the path: the entry the producer writes, and the same entry read back through `parse_health_body()` with the consumer's readiness decision. AC-3 is a claim about a report, so the round trip is what makes producer and consumer agree. The top-level `status` and `ready` are named as the axis that cannot carry a level (plan row 37), so the case does not claim they change.

## Alternatives considered
- One combined case for all stores — rejected: the invariant is per store and per owning reporting path, so a single case cannot name which path failed.

## Implementation
### Target file
`tests/integration/test_capacity_policy_invariant.py`
### Procedure
- Create the test with one case per store's owning reporting path.
- Feed each path a critical level from explicitly supplied thresholds and assert the reported availability is not normal.
### Method
- Reuse the integration style of the existing tests in this directory: build the paths through the public entry points rather than through private helpers.
- The ADR index row (Plan row 51) cites this file as the CI evidence, so the test must run in the CI job.
- Correction on the marker: `pytestmark` carries both `contract` and `integration`. `contract` is what `tools/check_test_taxonomy.py` requires for a module whose assertions trace to a requirement source, and the module docstring carries the `REQ-010` citation. `integration` is what makes CI run it: local iteration and full runs deselect the marker with `-m 'not integration'`, while `.github/workflows/ci.yml:93` runs every test with none deselected. Without the mark the cited evidence would not run.
- No subprocess is started: the file is an integration test because it uses real store files and real objects, not mocks. The fixtures in `tests/integration/conftest.py` are for the subprocess and socket cases and are not needed here.
- Correction on the store key: the capability name a case uses for the Agent's own stores is the store key, because the plan defines no capability name for them; the closed capability vocabulary in `shared.mcp_health_contract` is what the case asserts, not a name from the tool catalog.
### Details
- A store with no configured thresholds is out of the invariant: it assigns no level, so no path may report a level for it.

## Compatibility considerations
- New file; no existing test changes. The registry `__init__.py` and `conftest.py` in this directory already apply.
- The critical premise is built by inserting rows through SQLite so the measured file really exceeds the explicit threshold; no synthetic size value is written, and the integrity check on each store is asserted healthy so the level comes from the size rather than from a failed check.
- Seven cases: the five store paths, the unconfigured store the Details section keeps out of the invariant, and one case that asserts the store keys the cases read are the keys `CAPACITY_STORE_PATH_KEYS` defines. The mdq store is grown through its own `documents` table, because `shared.schema_fingerprint` validates the schema on open and an extra table would change the fingerprint.
- Ordering correction: the evidence citation lives in the ADR index row (Plan row 51), and the generated coverage manifest (Plan row 45) is generated from that row, so row 51 has to be applied before row 45 is regenerated. The work order in `memo3.md` lists 45 before 51; row 45 applies the ADR row change first, then regenerates the manifest.
- Post-implementation record: the `(new)` markers in Scope and in Implementation > Target file were removed once the file existed, because `tools/check_procedure_target_existence.py` and `tools/detect_stale_references.py` read a still-new claim as a contradiction after the target is created. The plan's frozen target row keeps its `(new)` label; only this document's claim was brought in line with the delivered file.

## Security considerations
- N/A: tests only; no runtime behavior.

## Rollback considerations
- N/A: revert the commit. The ADR row and the generated manifest must be reverted with it, since the evidence citation lives there.

## Validation plan
- `uv run pytest tests/integration/test_capacity_policy_invariant.py`
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- Every store's owning reporting path reports a critical store as degraded rather than normally available, and the test is the cited CI evidence for INV-23 (AC-3, AC-5).

## Out of Scope
- The ADR index row, the generated coverage manifest, and the readiness implementations.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-04 | 2026-12-04 | 7 cases. Corrections applied: rag has no reporting path (its health body is composed from deps in scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py:210, which no plan row modifies), so its case asserts the ingestion entry the plan assigns to that store; session and workflow share the one Agent readiness path, so the cases are per store key on one path; the level must come from a real measurement through CapacityCollector.measure_store() with explicitly supplied thresholds, so no case asserts a level it assigned itself. pytestmark is [contract, integration]: contract for the taxonomy checker with the REQ-010 citation, integration for the CI job that runs every test (.github/workflows/ci.yml:93). |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-04 | 2026-12-04 | This row is the test itself. Each case asserts the producer entry and the same entry read back through parse_health_body() plus the consumer readiness decision; the top-level status is not asserted as degraded, because status and ready come from deps and the posture. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-04 | 2026-12-04 | tests/integration/test_capacity_policy_invariant.py reports 7 passed. ruff format/check and mypy (--no-namespace-packages) pass on the file; check_test_taxonomy (module carries pytestmark contract with the REQ-010 citation, no baseline growth), generate_reference_table --check, lint-imports (10 kept) and the validation gates pass, including detect_stale_references on the file. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 2026-12-04 | — | documentation is Plan rows 45 and 51; nothing to update in this row. Row 51 cites this file as the CI evidence for INV-23, and row 45 regenerates the manifest from that row, so row 51 is applied before row 45. |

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
- **Requirement ID**: `REQ-010`, `AC-3`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `tests/integration/test_capacity_policy_invariant.py`
