## Goal
`REQ-004`: document at the per-request `build_llm_url(ctx.cfg.llm.llm_url)` call why it is derived from the live config and not read from `ctx.conv.llm_url`.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Overlap judgment (Plan Assumptions): compatible overlap with the startuprev007 Plan, which lands after this one.
- Evidence (Plan Step 2/3): `llm_url` is hot-reloadable (`config_field_registry.py`), `_LLM_SYNC_FIELDS` in `config_service_sync.py` omits it, so `ctx.conv.llm_url` keeps the startup value after a reload while `ctx.cfg` follows it.

## Design decisions
- Comment only; no code change.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives for the URL item (consume `ctx.conv.llm_url`, move the assignment, a derived property).

## Implementation
### Target file
`scripts/agent/services/session_title.py`

### Procedure
Add one comment in `SessionTitleService.generate` (the method containing the `ctx.services_required.http.post(` call) of `scripts/agent/services/session_title.py`.

### Method
Directly above the `build_llm_url(ctx.cfg.llm.llm_url)` argument of the `post` call add the comment: `# Derived per request from the live ctx.cfg: a reload can change llm_url, while ctx.conv.llm_url keeps the startup value.`

### Details
Do not change the call, the request body, or error handling.

## Compatibility considerations
Comment only; the URL string and every request are unchanged.

## Security considerations
N/A: no input, credential or permission handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run ruff check scripts/agent/services/session_title.py && uv run mypy --no-namespace-packages`; the session-title tests under `tests/agent/` (`rg -l "SessionTitle" tests/agent`) and `tests/agent/test_agent_factory.py` pass.

## Completion criteria
- The call site carries the reason comment; the diff of the file is that comment only.

## Out of Scope
Any behavior change of the title request.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the comment (Method above) | Completed | 20261215-095540 | 20261215-095540 | REQ-004 claims verified against current source: config_field_registry.py registers llm_url as hot-reloadable (allow_empty=True) and _LLM_SYNC_FIELDS in config_service_sync.py omits it; the call site is in SessionTitleService.generate as the procedure states; the comment was wrapped to two lines because pyproject sets line-length = 88, and the file diff is the comment only |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-095540 | 20261215-095540 | ruff, mypy, session-title tests ruff format/check, mypy, bandit and run_validation_gates pass on the changed file; targeted tests 152 passed (tests/agent/services/test_session_title.py, tests/agent/commands/test_agent_cmd_session.py, tests/agent/commands/test_command_blocking_offload.py, tests/agent/test_agent_factory.py); the full -n logical run reported 19705 passed, 1 skipped with no failure, so no baseline comparison was needed |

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
- **Source issue**: issues/20261214-092814_startuprev008_tighten-factory-builder-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-175114_startuprev008_tighten-factory-builder-helpers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191227
- **Related target files**: `scripts/agent/services/session_title.py`
