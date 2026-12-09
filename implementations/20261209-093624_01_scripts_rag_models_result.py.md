## Goal

Give `SanitizeResult` (REQ-004, detection audit trail by named category and count) the fields that
name the detection category and count it, so `patterns_detected` no longer has to carry raw regex
strings.

## Scope
**Release unit**: Refiner output boundary with the detection shape

## Assumptions

- `patterns_detected` keeps its name and stays a `list[str]`; only what its elements hold changes
  (category names instead of regex source strings). No consumer reads it outside
  `scripts/rag/utils.py` and `tests/rag/test_rag_pipeline.py` (verified this cycle by grep).
- `counts` is inserted before `patterns_detected` so the existing positional construction in
  `scripts/rag/utils.py:106-108` keeps working.
- This row is shared with `plans/done/20261206-201136_ragrem004_rag-pipeline-outcomes.md`; that plan
  is archived and its `SearchDiagnostics` fields are present in current source
  (`scripts/rag/models_result.py:80-92`), so this row adds on top without conflict.

## Design decisions

- `SanitizeResult` adds `categories (new)`: `tuple[str, ...]` and `counts (new)`: `dict[str, int]`,
  both defaulted, so existing call sites that pass only `text`, `was_sanitized`, `patterns_detected`
  keep working.
- The shape stays read-only (`@dataclass(frozen=True)` unchanged).

## Alternatives considered

- Reuse `patterns_detected` as a `dict[str, int]` alone. Rejected: it is the pinned field in
  `tests/rag/test_rag_pipeline.py` and would change that test's semantics rather than adding to it.
- Add no fields and derive the count from `patterns_detected` duplicates. Rejected: the current loop
  records each pattern at most once (`scripts/rag/utils.py:99-102`), so occurrences are unrecoverable.

## Implementation

### Target file
`scripts/rag/models_result.py`

### Procedure

Add the two fields to `SanitizeResult` (`scripts/rag/models_result.py:70-76`); change nothing else.

### Method

Plain dataclass field addition: no logic, no validation, no new dependency.

### Details

- Insert `categories: tuple[str, ...] = field(default_factory=tuple)` and
  `counts: dict[str, int] = field(default_factory=dict)` after `was_sanitized` and before
  `patterns_detected`.
- Update the dataclass docstring to name the two fields; `field` is already imported.

## Compatibility considerations

- Consumers: `scripts/rag/utils.py` (plan row 4, writes the new fields),
  `tests/rag/test_rag_pipeline.py` (plan row 7). No other consumer this cycle.
- Documentation: `docs/21_rag/rag_04_dto-models-types.md:88` pins the field set and is updated by
  plan row 14. `docs/91_security/security_01_architecture-and-trust-boundaries.md` cites the
  `was_sanitized` flag only, which is unchanged.
- `SanitizeResult` is not re-exported through `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`.

## Security considerations

- The audit trail must stay metadata-only: category names and counts, never document text. That
  constraint is enforced where the values are produced (`scripts/rag/utils.py`, plan row 4), not here.

## Rollback considerations

- Reverting this file alone breaks plan row 4, which constructs the new fields. Roll back the release
  unit, or this file together with `scripts/rag/utils.py`.

## Validation plan

- `uv run pytest tests/rag/test_rag_pipeline.py` (plan row 7 asserts the shape).
- Gates for this path per `rules/toolchain.md`.

## Completion criteria

- `SanitizeResult` exposes `categories` and `counts` with defaults, and the pinned tests observe them.
- Mutation check: removing either field must fail `tests/rag/test_rag_pipeline.py` (AC-3).

## Out of Scope

- Naming the categories and computing the counts (`scripts/rag/utils.py`, plan row 4).
- Any change to the other result DTOs in this file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Plan step 1, table row 1 |
| 2 | Add or update tests per Validation plan | Pending | — | — | Tests are plan row 7; this document does not modify a test file |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is plan row 14 |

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
- **Requirement ID**: `REQ-004` (detection recorded by named category and count, no document text)
- **Source issue**: `issues/20261125-093150_ragrem005_rag-rerank-context-trust.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-203143_ragrem005_rag-rerank-context-trust.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093624
- **Related target files**: `scripts/rag/models_result.py`
