## Goal
Add the enum canonical-source pointers to the package docstring (`REQ-001`) without changing its first line or `Import rules` block (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the module docstring. Not in scope: imports, `__all__`, re-exports, or the docstring's first line.

## Assumptions
- The first docstring line keeps its current form so the `missing separator` baseline entry for `__init__.py` (`tools/check_docstrings_baseline.txt:68`) stays accurate.
- Documentation-only; lightweight form.
- No overlap with another Frozen Plan on these files (`check_plan_target_overlaps.py`). The memory vocabulary deletion Issue (`memrev010`) names the pointer text; whichever lands second rewrites it in `scripts/agent/shared/__init__.py`.

## Design decisions
- Add a `Canonical sources` block after the purpose line: `ExtractionDecision, RetrievalMode -> agent.memory.enums` and `RiskLevel, ApprovalDecisionType -> agent.tool_enums`, preserving the original wording.
- No runtime import: the package's import rules forbid importing from `agent.memory`.

## Alternatives considered
N/A: relocating two lines of prose.

## Implementation
### Target file
`scripts/agent/shared/__init__.py`

### Procedure
1. Edit the docstring of `scripts/agent/shared/__init__.py`. 2. Run `tools/check_docstrings.py` and confirm it still reports OK.

### Method
Keep the `Import rules` block verbatim. Do not add an em-dash separator to the first line (that would stale the baseline entry).

### Details
`rg -n "Canonical sources" scripts/agent/shared/__init__.py` matches and both pointer lines are present.

## Compatibility considerations
N/A: docstring only.

## Security considerations
N/A: documentation text and gate data only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docstrings.py` (OK before the change, stale-baseline failure after deleting the file, OK after the baseline edit)
- `PYTHONPATH=scripts uv run python -c "import agent.shared, agent.shared.exceptions, agent.shared.retry_helper, agent.tool_approval"`
- `uv run pytest tests/tools/test_check_docstrings.py tests/agent`
- `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`, `uv run python tools/generate_reference_table.py --check`

## Completion criteria
- The docstring carries both enum pointers and the unchanged `Import rules` block (`REQ-001`).
- `tools/check_docstrings.py` reports OK (`REQ-004`).

## Out of Scope
- `scripts/agent/shared/exceptions.py` (it defines `StartupInterrupted` and stays), the real-declaration sub-2KB modules, static enforcement of the `agent/shared/` import rules, and the memory vocabulary deletion.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push; confirm whether the deploy tool removes the deleted file from `/opt/llm/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `Canonical sources` block to the package docstring | Completed | 20261215-220527 | 20261215-220527 | Pointer block added after the purpose line, Import rules block verbatim. Deviation from REQ-001 wording: ExtractionDecision omitted from the memory pointer because memrev010 landed first (commit 97472506b, scripts/agent/memory/enums.py has no ExtractionDecision); per the Plan Assumption the later landing rewrites the pointer. Line anchor drift: the __init__.py baseline entry is at :67, not :68. |
| 2 | Run the docstring gate | Completed | — | 20261215-220527 | check_docstrings.py OK, 256 grandfathered. Full validation plan also run: import sanity, tests/tools/test_check_docstrings.py + tests/agent 5776 passed, lint-imports 10 kept 0 broken, module size ALL OK, reference table no drift. |
| 3 | Update documentation: N/A | N/A | — | 20261215-220536 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-004` (relocate the enum pointers)
- **Source issue**: issues/20261214-141010_mcprev010_fold-shared-signpost-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-100126_mcprev010_fold-shared-signpost-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-102040
- **Related target files**: `scripts/agent/shared/__init__.py`
