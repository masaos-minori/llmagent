## Goal
Add the typed top-level `mdq_rag_mode` field to `AgentConfig` so the documented override has a real, typed home (`REQ-003`).

## Scope
**Release unit**: mdq-vocabulary-and-override

## Assumptions
- Plan UNK-02 and UNK-03 recommendations apply: the override is made real, and the key is startup-only (`[RESTART]`).
- No other file is required for the field to exist; the production validator derives its known keys from the `AgentConfig` fields (`scripts/agent/production_config_validator.py:153`), so the key becomes accepted automatically.

## Design decisions
- A plain `str` field with the default `"auto"` beside the neighboring top-level field `pending_timeout_minutes`; no enum, because the builder maps a raw string and the value rule lives in the validator (seq 04).

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-01 to UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/config_dataclasses.py`

### Procedure
- Add `mdq_rag_mode: str = "auto"` directly after `pending_timeout_minutes: int = 10` (`scripts/agent/config_dataclasses.py:483`), preceded by a one-line comment: `# MDQ/RAG hint override read at startup: auto, mdq, or rag (mode_classification.classify_and_inject_mode).`

### Method
- Edit the `AgentConfig` dataclass body only.

### Details
- The file is 20225 B against the 32768 B gate.

## Compatibility considerations
N/A: the only behavior changes are the ones recorded in the Plan (classifier-only terms keep the MDQ hint; an explicit override is honored; an invalid override value is rejected at load).

## Security considerations
N/A: no input, path, or trust boundary changes; the new value is checked against a closed set at load.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_config_dataclasses.py -q`
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; fast gates.

## Completion criteria
- `AgentConfig().mdq_rag_mode == "auto"` and the existing dataclass tests stay green.

## Out of Scope
- The builder read (seq 02), the validator rule (seq 04), and the shipped key (seq 06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the field | Completed | — | 20261222-174228 | Files: scripts/agent/config_dataclasses.py. Field added after pending_timeout_minutes with the procedure comment. Note: AgentConfig() needs db and maintenance arguments, so the completion criterion was verified as the dataclass field default (auto) instead of a bare AgentConfig() call. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-174228 | 20261222-181807 | ruff Pass; 103 passed on tests/agent/test_config_dataclasses.py; check_module_size Pass. mypy and the full suite run once at the end of the release unit. End-of-unit gates run: run_validation_gates.py --full reported mypy Pass, full-suite pytest Pass with --cov, diff-cover Pass (fail-under 90), all fast gates Pass. The only Fail was detect_stale_references on the still-open seq 09 procedure document: its Target file scripts/agent/mdq_rag_classifier.py was deleted by that procedure (source_missing is by design for a deletion procedure; rules/tool-gates.md: archived procedures are not checked). |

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
- **Requirement ID**: `REQ-003` (typed field)
- **Source issue**: issues/20261221-010543_replrev006_mdq-keyword-vocabulary-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-102614_replrev006_mdq-keyword-vocabulary-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-105643
- **Related target files**: `scripts/agent/config_dataclasses.py`
