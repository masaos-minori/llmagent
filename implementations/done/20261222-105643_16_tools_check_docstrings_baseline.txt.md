## Goal
Remove the deleted module's baseline row so `check_docstrings.py` does not report a stale entry (`REQ-004`).

## Scope
**Release unit**: mdq-vocabulary-and-override

## Assumptions
- Depends on seq 09.

## Design decisions
- Delete one line.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-01 to UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`tools/check_docstrings_baseline.txt`

### Procedure
- Remove the line `agent/mdq_rag_classifier.py	missing separator` (`tools/check_docstrings_baseline.txt:36`).

### Method
- Edit that line only; keep the file's sort order and trailing newline.

### Details
- Do not add a row for `mode_classification.py`; its docstring has a separator, and the Plan's docstring edit keeps the first line in the required form.

## Compatibility considerations
N/A: the only behavior changes are the ones recorded in the Plan (classifier-only terms keep the MDQ hint; an explicit override is honored; an invalid override value is rejected at load).

## Security considerations
N/A: no input, path, or trust boundary changes; the new value is checked against a closed set at load.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docstrings.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `check_docstrings.py` reports neither a stale entry nor a new violation.

## Out of Scope
- Other baseline rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the baseline row | Completed | — | 20261222-175323 | Removed the agent/mdq_rag_classifier.py row from tools/check_docstrings_baseline.txt. No row added for mode_classification.py. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261222-181841 | check_docstrings.py Pass (no new violations). End-of-unit run_validation_gates.py --full: all gates Pass except detect_stale_references on the still-open seq 09 document (by design for the deletion procedure). |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261221-010543_replrev006_mdq-keyword-vocabulary-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-102614_replrev006_mdq-keyword-vocabulary-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-105643
- **Related target files**: `tools/check_docstrings_baseline.txt`
