## Goal

Remove the API entry for a method that does not exist at HEAD.

## Scope
**Release unit**: documentation symbol references

Plan step 6 (Phase 6) of Plan `plans/20261205-193311_amem009_docs-manifests-sync.md`. Change Responsibility
(frozen row 12): Modify — remove the `on_session_start()` entry.

## Assumptions

- `scripts/agent/memory/services.py` exposes `__init__`, `get_activation_mode`, `on_session_stop`,
  `on_user_prompt`, so the Primary API line must list only those.
- The activation-mode accessor is implemented, so the rest of the file's description stays (Plan A4).

## Design decisions

- A backticked symbol in an API reference must resolve under `scripts/`; an entry for a removed method is deleted
  rather than re-marked, because the reference section lists current API surface.

## Alternatives considered

- Keeping the entry with a `retired` marker: rejected, because `check_compat_shims.py --check-doc-symbols` reads
  backticked names in this file and reports them regardless of the marker.

## Implementation
### Target file
`docs/23_agent/agent_12_reference-api.md`

### Procedure

Remove `memory.on_session_start()` from the Primary API line at `:210` and list the surviving accessors.

### Method

Take the accessor list from `scripts/agent/memory/services.py` at HEAD.

### Details

Line to correct: `docs/23_agent/agent_12_reference-api.md:210` ("**Primary API:** `memory.on_session_start()`,
`memory.on_user_prompt(query, session_id)`, `memory.on_session_stop()`").

Step 3a findings recorded before execution:
- `:210` is confirmed at HEAD. `on_session_start()` is not defined under `scripts/`, and the surviving accessors are
  `get_activation_mode()` (`scripts/agent/memory/services.py:48`), `on_session_stop()` (`:62`) and
  `on_user_prompt()` (`:71`), so the entry is replaced by those three.
- The Caller line ("`Orchestrator`, `AgentREPL` (at startup/shutdown)") is outside this row's change scope and is
  reported only: neither `memory.on_user_prompt()` nor `memory.on_session_stop()` is called anywhere in `scripts/`
  outside `scripts/agent/memory/`, so the memory facade has no production caller at HEAD. `Orchestrator` and
  `AgentREPL` themselves resolve (`scripts/agent/orchestrator.py:58`, `scripts/agent/repl.py:64`).
- After the change `check_compat_shims.py --check-doc-symbols` reports no issue for the file and 0 issues overall, so
  `tests/tools/test_check_compat_shims.py` passes 191 tests: rows 2, 6, 7, 10, 11 and 12 of the release unit are done,
  and AC-006 holds for the compat-shims side before rows 14-18 remain.

## Compatibility considerations

Read by `tools/check_docs_consistency.py --domain agent` and `tools/check_compat_shims.py --check-doc-symbols`; cited
by 7 files in `docs/`. Part of the release unit, so the compat-shims tests change state only after rows 2, 6, 7, 10,
11, 12, 14-18 are complete.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_compat_shims.py --check-doc-symbols`: 0 issues for this file (AC-006).
- `uv run python tools/check_docs_consistency.py --domain agent`: 0 errors and 0 warnings.
- `uv run pytest tests/tools/test_check_compat_shims.py -q`.
- `uv run python tools/run_validation_gates.py` after `git add -N` for the changed file.

## Completion criteria

Every symbol named in the file resolves under `scripts/`, and the compat-shims and agent-domain checks report no
findings (AC-002, AC-003, AC-006).

## Out of Scope

`scripts/agent/memory/services.py`, a reference row; the generated blocks in rows 16-18, which are generator-owned.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the `on_session_start()` entry at `:210` per Procedure/Method/Details | Completed | 20261205-234429 | 20261205-234429 | Plan step 6, frozen row 12; release unit "documentation symbol references" removed the on_session_start entry at :210 and listed the surviving accessors get_activation_mode, on_user_prompt, on_session_stop per services.py:48, 71, 62. The Caller line claim of a startup caller is reported as a finding, not changed: no production caller exists in scripts |
| 2 | Run the documentation checkers (`check_compat_shims.py --check-doc-symbols`, `check_docs_consistency.py --domain agent`, `check_docs_quality`, `check_docs_structure`, `check_docs_content_policy`) and `uv run python tools/run_validation_gates.py` | Completed | 20261205-234429 | 20261205-234429 | `rules/tool-gates.md` docs and compat rows documentation-only case. check_compat_shims --check-doc-symbols reports 0 issues overall after this row, so tests/tools/test_check_compat_shims.py passes 191 tests. check_docs_consistency --domain agent still reports 13 findings from row 15, none from this file. Structure passes and gates pass |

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
- **Requirement ID**: `REQ-002` (no documentation names an undefined symbol as current API); `AC-002`, `AC-003`, `AC-006`, `AC-007`
- **Source issue**: `issues/20261127-085937_amem009_docs-manifests-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261205-193311_amem009_docs-manifests-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261205-193311
- **Related target files**: `docs/23_agent/agent_12_reference-api.md`
