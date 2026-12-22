## Goal
Reject an unknown `mdq_rag_mode` string at config load so a typo cannot silently disable the override (`REQ-008`).

## Scope
**Release unit**: mdq-vocabulary-and-override

## Assumptions
- Depends on seq 01 (the key is known to the validator through the field).
- Plan UNK-05 recommendation applies. Without the rule, `resolve_mode` ignores an unknown value and falls back to the classifier.

## Design decisions
- Mirror the sibling rule `_pending_timeout_error` (`scripts/agent/production_config_validator.py:228-240`) and its call site (`:318-321`): a module-level pure helper returning the message or `None`, recorded through `self._record(errors, warnings, msg)`; messages start with the key name.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-01 to UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/production_config_validator.py`

### Procedure
- Add `_MDQ_RAG_MODES: frozenset[str] = frozenset({"auto", "mdq", "rag"})` (new) and `def _mdq_rag_mode_error(value: object) -> str | None:` (new) after `_pending_timeout_error`: `type(value) is not str` returns `"mdq_rag_mode must be a string"`; a value outside the set returns `f"mdq_rag_mode must be one of 'auto', 'mdq', 'rag': {value!r}"`; otherwise `None`.
- In `validate()`, after the `pending_timeout_minutes` block (`:318-321`), add `if "mdq_rag_mode" in config:` then `mode_err = _mdq_rag_mode_error(config["mdq_rag_mode"])` and record it when not `None`, with a one-line comment naming the Plan (replrev006 REQ-008).

### Method
- Edit `scripts/agent/production_config_validator.py` only; do not touch the unknown-key pass.

### Details
- The module is 18774 B against the 32768 B gate.

### Companion test files
- `tests/agent/test_production_config_validator.py`
  - Procedure: Add `TestProductionConfigValidatorMdqRagMode` (new) after `TestProductionConfigValidatorPendingTimeout` (`:654-689`): a parametrized rejected-value test (`"mdc"`, `""`, `"MDQ"`, `1`, `True`, `None` all report an error containing `mdq_rag_mode`), an accepted-value test (`"auto"`, `"mdq"`, `"rag"` report nothing mentioning the key), and an absent-key test, each mirroring the sibling class's `ProductionConfigValidator().validate({...})` calls.
  - Validation: `uv run pytest tests/agent/test_production_config_validator.py -q`.

## Compatibility considerations
N/A: the only behavior changes are the ones recorded in the Plan (classifier-only terms keep the MDQ hint; an explicit override is honored; an invalid override value is rejected at load).

## Security considerations
N/A: no input, path, or trust boundary changes; the new value is checked against a closed set at load.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_production_config_validator.py -q`
- mypy and the fast gates; diff-scoped coverage `--fail-under=90`.

## Completion criteria
- The rule rejects out-of-set and non-string values naming the key and accepts the three values and an absent key.

## Out of Scope
- Normalizing case; changing `resolve_mode`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the helper and the call-site rule | Completed | — | 20261222-174540 | Files: scripts/agent/production_config_validator.py. _MDQ_RAG_MODES and _mdq_rag_mode_error added after _pending_timeout_error; the validate() rule added after the pending_timeout_minutes block. |
| 2 | Add the rule tests | Completed | — | 20261222-174540 | Files: tests/agent/test_production_config_validator.py. TestProductionConfigValidatorMdqRagMode added after TestProductionConfigValidatorPendingTimeout, mirroring its rejected/accepted/absent shape. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-174540 | 20261222-181841 | End-of-unit run_validation_gates.py --full: mypy Pass, full-suite pytest Pass with --cov, diff-cover Pass (fail-under 90), all fast gates Pass. The only Fail was detect_stale_references on the still-open seq 09 procedure document (its Target file was deleted by that procedure; by design, archived procedures are not checked). |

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
- **Requirement ID**: `REQ-008` (load-time value rule)
- **Source issue**: issues/20261221-010543_replrev006_mdq-keyword-vocabulary-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-102614_replrev006_mdq-keyword-vocabulary-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-105643
- **Related target files**: `scripts/agent/production_config_validator.py`, `tests/agent/test_production_config_validator.py`
