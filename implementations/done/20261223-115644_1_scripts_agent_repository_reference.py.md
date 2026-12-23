## Goal
A new module holds the snapshot access, exact counting, selection, and framing, and returns the block or `None` (REQ-001, REQ-003).

## Scope
**Release unit**: reference extraction
- In scope: `scripts/agent/repository_reference.py`.
- Out of scope: The selection and framing rules, the episodic step, and the injection order.

## Assumptions
- Plan order: sessref005 and sessref004 are implemented first, so the manager has no removed constructor parameters and already uses `is_ephemeral_message`.
- The Plan names the slim manager method; it is called _append_repository_reference (see row 2) so that none of the three helper names remain in the manager (AC-2).
- The module is `agent/repository_reference.py` (outside the `repository_context` package, because it reads `AgentContext`).

## Design decisions
- Move code and tests unchanged; only names, patch targets, and the failure-boundary split change.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`scripts/agent/repository_reference.py` (new)

### Procedure
Create the module with the public async function `build_repository_reference` (new) and the private helpers `_exact_count_lookup` and `_measure_candidate_counts`.

### Method
Create the file.

### Details
- `async def build_repository_reference(ctx: AgentContext, line: str) -> str | None`: returns `None` when the section is disabled, when `ctx.cfg.llm.context_token_limit` is 0, or when nothing is selected; otherwise the framed block `"\n".join(frame(section) for section in result.selected)`.
- Body moved unchanged from the manager: snapshot from `ctx.repository_context` or `swap(None, build_candidate(repo_cfg, resolve_repo_root()))`, `_exact_count_lookup`, `select(...)`, and the write `ctx.services_required.repository_context = result.snapshot`; no history write.
- `_exact_count_lookup(ctx, query, snapshot)` and `_measure_candidate_counts(candidates, tokenize_url, http)` become module functions; imports: `httpx`, `resolve_repo_root`, `TokenizerUnavailableError`, `get_exact_token_count`, `REASON_TOKENIZER_FAILURE`, and the repository_context API names.
- Module docstring: the fail-closed paragraph moved from the manager docstring. The exact-count debug message is logged by this module's logger.
- Exceptions are not caught here; the manager's boundary catches them.

## Compatibility considerations
Appended messages, recorded counters, and fail-closed behavior are identical to before.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run mypy scripts/agent/repository_reference.py`: no issue.
- `uv run lint-imports`: kept.
- `uv run python tools/check_module_size.py`: ok.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`: returns the framed block or `None`, no history write.

## Out of Scope
- The selection and framing rules, the episodic step, and the injection order.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-120320 | 20261223-120320 | Implemented; gates and tests/agent pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-120320 | 20261223-120320 | Implemented; gates and tests/agent pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-120320 | 20261223-120320 | Implemented; gates and tests/agent pass |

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
- **Requirement ID**: REQ-001, REQ-003
- **Source issue**: issues/20261223-003105_sessref006_extract-reference-injection.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014737_sessref006_extract-reference-injection.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-115644
- **Related target files**: `scripts/agent/repository_reference.py`
