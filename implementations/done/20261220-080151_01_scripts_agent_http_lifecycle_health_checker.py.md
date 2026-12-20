## Goal

Delete the dead `getattr` health-URL fallback and the hardcoded `_DEFAULT_HEALTH_URL` from
`HealthChecker.verify_running_async` (REQ-001, dead code with wrong-server risk), enforce the
url-required caller contract with an explicit call-time error, and update the method docstring
(REQ-003, docstring states the enforced contract).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/http_lifecycle_health_checker.py` is modified by this document. The
  contract test is the Plan row 2 target and is covered by its own document
  (`implementations/20261220-080151_02_tests_agent_test_http_lifecycle_health_check.py.md`).

## Assumptions

- UNK-01: in-repo scan found no caller relying on the default URL; out-of-repo callers are not
  inspectable. Per the Issue's AI Implementation Instruction, this implementation starts only
  after the owner confirms deletion (Needs confirmation, non-blocking caveat).
- `McpServerConfig` has no `health_url` attribute, so the `getattr` default is the only
  reachable fallback value today (Plan evidence; confirms the claim is not stale).

## Design decisions

- Enforce the caller contract with `ValueError` raised at call time when `url` is `None`
  (Plan T-01 fixes the error type); do not keep any default-URL path.
- `getattr(cfg, "health_url", ...)` is removed entirely rather than rewritten as an attribute
  check, because the contract the Plan enforces is caller-supplied `url`.

## Alternatives considered

- Keep `getattr` with `None` default and only remove the constant: rejected — it preserves the
  wrong-server risk the Plan targets and contradicts REQ-001.

## Implementation
### Target file
`scripts/agent/http_lifecycle_health_checker.py`

### Procedure
1. Delete the `_DEFAULT_HEALTH_URL` constant at line 48.
2. Replace `target_url = url or getattr(cfg, "health_url", _DEFAULT_HEALTH_URL)` at line 268 and
   the `None` guard at line 270 with: use `url` directly and raise `ValueError` when it is
   `None`.
3. Update the `verify_running_async` docstring: remove the fallback sentence (lines 251-252) and
   state that `url` is required and `ValueError` is raised when it is missing.

### Method
Deletion plus a two-line guard rewrite; docstring edit. No new imports.

### Details

- The error message should name the missing `url` argument and the caller contract; no URL value
  is interpolated into the message (redaction rule in the docstring).
- `logged_url = redact_url(target_url)` and the timeout resolution are unchanged.

## Compatibility considerations

- No in-repo caller relies on the default (Plan evidence: all call sites pass `url` explicitly,
  including the `mgr` path that builds `cfg.url.rstrip("/") + "/health"`).
- Existing tests never hit the default constant (Plan T-02).

## Security considerations

- Removing the hardcoded `http://localhost:8080/health` default eliminates the wrong-server
  health-check risk; the redaction-before-logging behavior is unchanged.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Static baseline (re-run at implementation): `uv run radon cc scripts/agent/http_lifecycle_health_checker.py -s`
  (plan baseline: `verify_running_async` B (7), deletion lowers branch count);
  `uv run vulture scripts/agent/http_lifecycle_health_checker.py --min-confidence 80`;
  `uv run bandit -c pyproject.toml scripts/agent/http_lifecycle_health_checker.py`.
- Tests: `uv run pytest tests/agent/test_http_lifecycle_health_check.py` (row-2 contract test
  plus existing tests).
- Gates: `uv run python tools/run_validation_gates.py`; diff coverage per `rules/toolchain.md`
  section 7 threshold 90 when the change lands.

## Completion criteria

- No `getattr` fallback or default URL constant remains in the file; a call without `url` raises
  `ValueError`; the docstring matches the enforced contract; the targeted test file passes.

## Out of Scope

- `get_effective_health_timeout` path (Plan Out-of-Scope).
- Test file changes (row-2 document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Start only after owner confirms deletion (UNK-01, per the Issue's AI Implementation Instruction) UNK-01 owner-confirmation gate resolved per memo3 instruction (proceed with recommended option, deletion); in-repo scan confirmed no caller relies on the default. Args-line 'Optional override URL' also updated to the required contract (same docstring, REQ-003). |
| 2 | Run the validation sequence (`rules/toolchain.md`) including the targeted test file | Completed | — | — | Same owner-confirmation gate applies Targeted: 31 passed. Radon B(6) (baseline B(7), lower as predicted); vulture clean; bandit: 1 pre-existing Low (B404 subprocess import, informational). Docs: no docs claim the default URL (grep 0 hits). End-of-batch coverage run pending. End-of-batch run: filtered full suite 20204 passed/1 skipped; diff-cover 90% on changed lines (>=90, 1 line uncovered). |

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
- **Requirement ID**: `REQ-001` (delete dead fallback and constant), `REQ-003` (docstring contract wording)
- **Source issue**: issues/20261219-215122_mcpcallrev002_dead-health-url-fallback.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-235722_mcpcallrev002_dead-health-url-fallback.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-080151
- **Related target files**: `scripts/agent/http_lifecycle_health_checker.py`
