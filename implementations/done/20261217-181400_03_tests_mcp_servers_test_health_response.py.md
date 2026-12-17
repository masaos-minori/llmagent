## Goal

Add the missing purity test to `tests/mcp_servers/test_health_response.py`: a `/health` dedup read
on an unconfigured dispatcher must leave `_dedup_disabled`/`_dedup_start_state` unchanged, log
nothing, and return `{}` — the behavior the new accessor guarantees but nothing tested today
(mcpsrvrev010 REQ-004).

## Scope
**Release unit**: dispatch.py + health_response.py + test file

Commit together with the other two Scope paths of this Plan (Plan `## Release units`): the new test
asserts against the accessor added in `scripts/mcp_servers/dispatch.py` and the swapped call site in
`scripts/mcp_servers/health_response.py` — the three files are one atomic change.

- In scope (this document): one new test (plus the `logging` import it needs); every existing test
  byte-identical.
- Out of this document: the accessor addition (document seq 01) and the call-site swap (document
  seq 02).

## Assumptions

- Anchors revalidated at HEAD `2c35758f7` (Plan Assumptions revalidation note; the file is
  byte-identical to the freeze): 35 collected; stand-in `"dedup": "gen=1;schema=deadbeef"` at
  `:101`; `seeded_store` monkeypatches `dispatch._dedup_store`/`_dedup_config` at `:131-132`;
  `class TestPayloadWithoutPosture` and `test_no_posture_publishes_only_the_existing_keys` at
  `:156/:160`; `rg caplog` in the file is empty — the purity contract is untested today.
- The test module already imports `mcp_servers.dispatch as dispatch` and `dedup_health_details`
  from `mcp_servers.health_response`; the production function imports the same `mcp_servers.dispatch`
  module object, so monkeypatching the test's `dispatch` reaches production state (mechanism proven
  by `:131-132`). The file does not yet import `logging` — add it to the stdlib import block.

## Design decisions

- Keep monkeypatching the module globals (Plan Assumptions Q2 / UNK-02 disposition): the accessor
  reads the globals at call time precisely so these injections keep working; a public injection
  seam is a separate future change.
- New test class beside `TestPayloadWithoutPosture` rather than editing an existing test: no test
  is removed or rewritten (Plan Tests).

## Alternatives considered

- Asserting via `seeded_store`-style configured tests: rejected — the purity claim is about the
  unconfigured path (state and logs), which the existing posture tests never observe; `rg caplog`
  empty confirms the gap (Plan Background).

## Implementation
### Target file
`tests/mcp_servers/test_health_response.py`
### Procedure
1. Add `import logging` to the stdlib import block (after `import json`).
2. Add one test class after `TestPayloadWithoutPosture` (or at the end of the file), shaped as:

   ```python
   class TestDedupReadIsPure:
       """A /health dedup read on an unconfigured dispatcher changes nothing (D-6 purity)."""

       def test_unconfigured_read_keeps_state_and_logs_nothing(
           self, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
       ) -> None:
           monkeypatch.setattr(dispatch, "_dedup_store", None)
           monkeypatch.setattr(dispatch, "_dedup_config", None)
           before_disabled = dispatch._dedup_disabled
           before_state = dispatch._dedup_start_state

           with caplog.at_level(logging.WARNING):
               block = dedup_health_details()

           assert block == {}
           assert dispatch._dedup_disabled == before_disabled
           assert dispatch._dedup_start_state == before_state
           # Contrast: calling dispatch._dedup_context() here would flip the start state and
           # emit the "not configured" warning — the accessor must never do either.
           assert "not configured" not in caplog.text
   ```

3. Change no existing test or fixture: `seeded_store`, the `:131-132` monkeypatches, and the 35
   collected tests stay byte-identical (REQ-005, AC-4).
### Method
One additive test class plus one import line; run order per the Plan Tests section:
`uv run pytest tests/mcp_servers/test_health_response.py` (35 -> 36), then
`tests/mcp_servers/shell/test_shell_preview_no_side_effect.py` (5, unchanged).
### Details

- The monkeypatch-to-None preconditions make the unconfigured posture explicit and independent of
  test order; monkeypatch restores the globals after the test.
- The caplog assertion targets the dispatch logger's "durable dedup store not configured" warning
  text via the "not configured" substring (AC-3).

## Compatibility considerations

- The file's module docstring needs no change: it already describes the dedup block contract, and
  the new class documents itself.
- `tests/` is not deployed; no runtime impact. The shell-preview witness file
  (`test_shell_preview_no_side_effect.py:199/:247` direct `dispatch._dedup_store` reads) is
  untouched and is itself the AC-4 injection proof.

## Security considerations

- N/A: test-only addition; it asserts the absence of state mutation and logging on the monitoring
  path.

## Rollback considerations

- N/A: revert the single 010 commit; the test references the accessor, so reverting it alone would
  leave no purity coverage (Plan Release units).

## Validation plan

- Scoped, after all three release-unit edits are in the working tree: `uv run pytest
  tests/mcp_servers/test_health_response.py -q` passes with 36 collected (AC-3); `uv run pytest
  tests/mcp_servers/shell/test_shell_preview_no_side_effect.py -q` passes with 5 collected
  unchanged (AC-4); `rg -n caplog tests/mcp_servers/test_health_response.py` now non-empty.
- Batch gates at end of the release unit (run once for the unit): `uv run pytest
  tests/mcp_servers` (execution-time baseline, +1 collected), the full marker-filtered suite,
  `uv run ruff check scripts tests`, and `uv run python tools/run_validation_gates.py --full`.

## Completion criteria

- `tests/mcp_servers/test_health_response.py` collects 36 and all pass, with the new test asserting
  `{}`, unchanged `_dedup_disabled`/`_dedup_start_state`, and no "not configured" log record
  (REQ-004, AC-3).
- The 35 pre-existing tests are byte-identical and pass; `git diff --stat` lists exactly the three
  Scope paths (AC-4, AC-5).

## Out of Scope

- The accessor addition (document seq 01) and the call-site swap (document seq 02).
- Every existing test and fixture in this file, and `test_shell_preview_no_side_effect.py`
  (read-only witness).
- Switching tests to a public injection seam (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-190851 | 20261217-190851 | Added import logging and the TestDedupReadIsPure class with the state-unchanged and no-warning test; existing tests untouched |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: this row's implementation IS the test addition (Plan row 3) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-190851 | 20261217-190851 | Scoped validation 2026-12-17: test_health_response 36 passed (35 + 1), shell preview witness 5 passed unchanged; ruff clean |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: no docs change (Plan Documentation Impact) |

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
- **Requirement ID**: REQ-004, REQ-005
- **Source issue**: issues/20261214-174010_mcpsrvrev010_replace-dedup-getattr.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-082334_mcpsrvrev010_replace-dedup-getattr.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-181400
- **Related target files**: `tests/mcp_servers/test_health_response.py`
