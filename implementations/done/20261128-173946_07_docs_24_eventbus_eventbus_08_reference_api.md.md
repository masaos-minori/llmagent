## Goal
- Regenerate the EventBus reference document so its `auth.py` table lists `publish_generation_if_current` (new) (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 23 unchanged, 0 changed).
- Sequencing (Step 2 overlap judgment): the admin TTL-precedence Plan (adrr001) is archived but its procedures are not yet executed; they edit `scripts/eventbus/admin_route.py`, `tests/eventbus/test_admin_topics_authorization.py`, and the ADR-013 Decision Detail 12. `plan_dependency_order.py` reports this Plan ready because adrr001 left `plans/`, but its procedures MUST be implemented first; re-read the target before editing. Line numbers are deliberately not cited.
- The `auth.py` table of `docs/24_eventbus/eventbus_08_reference_api.md` is a guarded generated block (ADR-015 INV-01); it is never hand-edited.

## Design decisions
- Produced by the same generator run as procedure 06; run it once and review both diffs.

## Alternatives considered
N/A: generated output.

## Implementation
### Target file
`docs/24_eventbus/eventbus_08_reference_api.md`

### Procedure
1. Confirm procedure 06's `uv run python tools/generate_reference_table.py --manifests --type eventbus` run already updated this file (the bare invocation errors: `--type is required unless --check or --manifests is given`).
2. Review `git diff docs/24_eventbus/eventbus_08_reference_api.md`: expect one added row under `scripts/eventbus/auth.py`.

### Method
- Stop and report on unrelated drift; do not hand-edit.

### Details
- English only; the row text comes from the docstring first line.

## Compatibility considerations
N/A: generated documentation.

## Security considerations
N/A: no credential content.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/generate_reference_table.py --check`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The table lists the new function and the generator check reports no drift.

## Out of Scope
- Hand edits; the manifest (procedure 06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate and review `docs/24_eventbus/eventbus_08_reference_api.md` | Completed | 20261129-041034 | 20261129-042010 | Updated by procedure 06 generator run. git diff docs/24_eventbus/eventbus_08_reference_api.md: one added row under scripts/eventbus/auth.py for publish_generation_if_current. No hand edit, no unrelated drift. |
| 2 | Run `uv run python tools/generate_reference_table.py --check` and the documentation gates | Completed | — | 20261129-042010 | generate_reference_table.py --check -> No drift found. run_validation_gates.py (fast, base master) -> all listed gates Pass, including check_docs_quality, check_docs_content_policy, check_docs_structure (docs/**/*.md: All checks passed), check_docs_consistency --domain eventbus (No issues found), check_docs_japanese, check_tool_descriptions_sync. check_docs_content_policy reports one pre-existing warning in the untouched docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md:85 (error-handling table); it exists at HEAD 735b8ca89 and is out of scope here. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | `run_validation_gates.py` reported `check_module_size_tools` Fail: `tools/check_docs_structure.py` grew 28436 -> 28716 B past its recorded baseline, because the dated re-acceptance comment adrr001 procedure `20261128-173757_04` added to `SIZE_EXCEPTIONS` (ADR-013 ceiling 33889 -> 34153) made the checker exceed a baseline that only shrinks. Resolved by the sanctioned split path: `module_nodes.py extract` moved the 10513 B `SIZE_EXCEPTIONS` node (lines 81-218) verbatim to `tools/_docs_size_exceptions.py`, which the checker imports unchanged so `tests/tools/test_check_docs_structure.py` and `tests/tools/test_generate_reference_table.py` keep working; `tools/TOOL_DESCRIPTIONS.md` documents the new shared base and `tools/check_module_size_tools_baseline.txt` was tightened with `--update-baseline` (the stale 28436 B entry removed). Gates re-run: `check_module_size` and `check_module_size_tools` Pass, `check_tool_descriptions_sync` No issues found, mypy clean (639 source files), pytest tests/tools -q -> 2652 passed, `run_validation_gates.py` all Pass. | yes | 20261129-042010 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-005` (generated reference names the new function)
- **Source issue**: issues/20261125-103308_adrr002_authz-publication-invariant.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-172526_adrr002_authz-publication-invariant.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-173946
- **Related target files**: `docs/24_eventbus/eventbus_08_reference_api.md`