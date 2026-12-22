## Goal
Merge the classifier into this module with one 11-term vocabulary, read the config field directly, and stop the validation pass from second-guessing an explicit override (`REQ-001`; `REQ-002`; `REQ-003`; `REQ-007`).

## Scope
**Release unit**: mdq-vocabulary-and-override

## Assumptions
- Depends on seq 01 (the field must exist for the direct read; mypy sees `ctx.cfg` as `AgentConfig`).
- Plan UNK-01 (11-term set) and UNK-04 (explicit override exempt from validation) recommendations apply; Background records the enumeration that rules out the union.
- ADR-019 conditions: the import-graph scan and `lint-imports` (Phase 1) pass before this edit, and the test import is moved (companion test, same step) before seq 09 deletes the old module.

## Design decisions
- Keep public names and behavior of `MdqRagMode`, `classify_query`, `resolve_mode`, `classify_and_inject_mode` unchanged; only the module they live in, the vocabulary source, the config read, and the validation guard change.
- Decision flow: `config_mode = ctx.cfg.mdq_rag_mode`; `mode = resolve_mode(query, config_mode)`; `overridden = config_mode in (MdqRagMode.MDQ, MdqRagMode.RAG)`; the MDQ availability fallback stays for both; `_validate_classification` runs only when `not overridden`.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-01 to UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/mode_classification.py`

### Procedure
- Replace `from agent.mdq_rag_classifier import MdqRagMode, resolve_mode` (`scripts/agent/mode_classification.py:8`) with `from enum import StrEnum`, and define `MdqRagMode(StrEnum)` (new; `AUTO="auto"`, `MDQ="mdq"`, `RAG="rag"`, one-line docstring copied from the classifier).
- Replace the 5-term `_MDQ_KEYWORDS` (`:12-14`) with the classifier's 11-term frozenset (`heading`, `headings`, `outline`, `hierarchy`, `section`, `markdown structure`, `toc`, `table of contents`, `.md`, `structure`, `formatting`); keep `_RAG_KEYWORDS`.
- Move `classify_query` and `resolve_mode` (bodies unchanged) above `_validate_classification`.
- In `classify_and_inject_mode`: replace `getattr(ctx.cfg, "mdq_rag_mode", None)` (`:49`) with `ctx.cfg.mdq_rag_mode`; add `overridden = config_mode in (MdqRagMode.MDQ, MdqRagMode.RAG)` after `resolve_mode`; change the validation condition at `:65` to `if not overridden and not _validate_classification(query, mode):`.
- Extend the module docstring (keep the first line): the vocabulary is the classifier's set and is shared by classification and validation (a result from the classifier always satisfies the MDQ side of the validation); an explicit `mdq`/`rag` override is deterministic routing and is not validated; the validation pass keeps only its RAG-side warning for classifier-derived results; `reference`, `definition`, and `schema` are deliberately not MDQ terms. This records the classifier's rationale (query-string only, no I/O, no LLM calls) before the old module is deleted.

### Method
- Edit `scripts/agent/mode_classification.py` only; the old module still exists until seq 09 and nothing imports it after this edit.
- The merged module is about 4 kB against the 32768 B gate.

### Details
- Do not change `_mode_hint`, the availability fallback, or the `append_message(..., source="cmd_handler")` call.

### Companion test files
- `tests/agent/test_mode_classification.py`
  - Procedure: Change the import at `:12` from `agent.mdq_rag_classifier` to `agent.mode_classification` (this must land before the old module is deleted, ADR-019). Add `test_classifier_only_term_keeps_the_mdq_hint` (new) (new, parametrized: `"show me the table of contents"`, `"toc"`, `"list the headings"`, `"README.md"`, `"formatting rules"`; `mdq_rag_mode="auto"`, MDQ tools present, expect the MDQ hint), `test_reference_definition_schema_alone_stay_rag` (new) (new, parametrized: `"explain the reference implementation"`, `"definition of done"`, `"what is the schema of the table"`; expect the RAG hint), `test_explicit_mdq_override_is_not_downgraded_by_validation` (new) (new: `mdq_rag_mode="mdq"`, query `"hello"`, MDQ tools present, expect the MDQ hint) and `test_explicit_mdq_override_still_falls_back_when_tools_are_missing` (new) (new: `mdq_rag_mode="mdq"`, no MDQ tools, expect the RAG hint). Use `_make_ctx` (`:21-24` keeps the `MagicMock` shape) and `_ephemeral_msgs`; append after `test_config_override_takes_precedence_over_query_content` (`:83-92`) and keep every existing test unchanged.
  - Validation: `uv run pytest tests/agent/test_mode_classification.py -q`; the override-downgrade test fails on the pre-change module.

## Compatibility considerations
N/A: the only behavior changes are the ones recorded in the Plan (classifier-only terms keep the MDQ hint; an explicit override is honored; an invalid override value is rejected at load).

## Security considerations
N/A: no input, path, or trust boundary changes; the new value is checked against a closed set at load.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_mode_classification.py tests/mcp_servers/mdq/test_mdq_rag_boundary.py tests/agent/test_orchestrator.py -q`
- mypy, ruff, fast gates; diff-scoped coverage `--fail-under=90`.

## Completion criteria
- One `_MDQ_KEYWORDS` definition remains under `scripts/agent`, no `getattr` config read remains, and an explicit override is honored.

## Out of Scope
- The deleted module (seq 09) and the validation pass's RAG branch.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the symbols and the single vocabulary | Completed | — | 20261222-174902 |  |
| 2 | Switch the config read and the validation guard | Completed | — | 20261222-174902 |  |
| 3 | Extend the module docstring | Completed | — | 20261222-174902 |  |
| 4 | Update the tests | Completed | — | 20261222-174902 |  |
| 5 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261222-174902 | Files: scripts/agent/mode_classification.py, tests/agent/test_mode_classification.py. MdqRagMode, 11-term _MDQ_KEYWORDS, classify_query, resolve_mode merged into mode_classification; ctx.cfg.mdq_rag_mode direct read; overridden guard added. Test import moved from agent.mdq_rag_classifier to agent.mode_classification; four new tests appended after test_config_override_takes_precedence_over_query_content. 180 passed on the procedure validation trio; ruff Pass. mypy, full suite and diff-cover run once at the end of the release unit. |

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
- **Requirement ID**: `REQ-001` (merge), `REQ-002` (routing), `REQ-003` (direct read), `REQ-007` (override honored)
- **Source issue**: issues/20261221-010543_replrev006_mdq-keyword-vocabulary-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-102614_replrev006_mdq-keyword-vocabulary-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-105643
- **Related target files**: `scripts/agent/mode_classification.py`, `tests/agent/test_mode_classification.py`
