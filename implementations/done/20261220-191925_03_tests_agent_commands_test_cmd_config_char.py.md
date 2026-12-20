## Goal

Add the targeted contract test class that ties the `/stats` help string and the `_cmd_stats` docstring to the rows the handler actually prints, so a future statistics change cannot reintroduce an unprinted claim (REQ-004).

## Scope
**Release unit**: help string, docstring, and the tie test

Frozen row 3 of `plans/20261220-131402_cmdrev003_stats-help-unprinted-rows.md`. One file is modified: this test file, by appending one class. The help string is sibling document seq 01 and the docstring is sibling document seq 02; all three land in one commit because the class asserts the post-change strings.

This row is not a companion: two rows name it in their `Related Tests` cells (`check_plan_target_rows.py`: companion test rows 0, documents to generate 3), so it gets its own document.

## Assumptions

- Step 3a re-verified the Plan's citations for this row against current source at HEAD `7bd251585`: the file is 282 lines, the existing `/stats` characterization coverage is `TestStatsRepositoryContextLine` at `tests/agent/commands/test_cmd_config_char.py:249-282`, and the `_make_stats_ctx` fixture is at `tests/agent/commands/test_cmd_config_char.py:48-72` (the Plan cited `:249-281`, the class ends at `:282`).
- The fixture sets `ctx.services_required.memory = None`, which suppresses the memory rows, so the new class supplies live `MemoryCounters` for its own run; without that the memory group would have no printed row and the tie would fail by construction, not by the contract.
- `MagicMock` and `Any` are already imported at `tests/agent/commands/test_cmd_config_char.py:10-11`; the class needs one new module-level import, `from agent.commands.command_defs_list import _COMMANDS`, which the commands test suite already uses (for example `tests/agent/commands/test_command_defs.py:9`). `MemoryCounters` is imported inside the test, matching `tests/agent/commands/test_agent_cmd_config.py:214-220`.
- Overlap judgment (report-only, `check_plan_target_overlaps.py`): this file is also targeted by `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`, which adds latency-related coverage for the display block this class does not read (the class asserts group-to-row mapping for named groups only, and latency is not a named group). Compatible — sequencing, not conflict, in the recommended order where this plan executes first.
- No existing test pins the help string or the docstring content, so the appended class is the only assertion change; the existing characterization tests are not edited (REQ-005).

## Design decisions

- The tie is expressed as a group name to printed row marker mapping owned by the test, since the Plan's `Documentation Impact` forbids a prose list of printed rows and the test is the enforcement point (`REQ-001`, `UNK-01`, recommended branch).
- The mapping keys are the six groups the sibling documents write: turns, tool calls, error counts, token counts, memory embedding state, Repository Context aggregate state. Adding a key is a no-op until the handler prints the row; naming a group outside the mapping is what fails.
- Markers are the exact `key : ` prefixes from the handler, so the test reads the printed output rather than the ViewModel, and it stays green while formatting is unchanged (REQ-005).

## Alternatives considered

- Asserting on `StatsViewModel` fields instead of printed output: rejected, the contract is about what `/stats` prints, and the ViewModel can carry a field with no printed row.
- Extending `tools/check_docs_consistency.py` (GV-023): rejected by the Plan's recorded decision; the alternative branch stays open with the maintainer (`UNK-01`).

## Implementation
### Target file
`tests/agent/commands/test_cmd_config_char.py`

### Procedure

Add the module-level `_COMMANDS` import after the existing `agent.commands.cmd_config` import, then append the `TestStatsHelpNamesPrintedRows` (new) class at the end of the file, after `TestStatsRepositoryContextLine` (`:282`). Do not edit the existing tests or the fixture.

### Method

Three tests, all through the existing `_Config` wrapper and the existing fixture: one ties the help string's group list to printed rows, one ties the docstring's group list to printed rows, one asserts neither names a group without a row. Group names are parsed from the strings themselves, so the class fails on any group not in the mapping, including a reintroduced cache-hit or RAG-hit claim. No skip, no weakened assertion, no baseline entry.

### Details

- New import line: `from agent.commands.command_defs_list import _COMMANDS` (isort places it after `from agent.commands.cmd_config import _ConfigMixin` at `:13`).
- The appended class, every line under the 88-char `ruff format` limit:

  ```python
  class TestStatsHelpNamesPrintedRows:
      """Help and docstring name only groups the handler prints (REQ-004)."""

      # Group name in the help string or the docstring -> the printed row marker.
      _GROUP_ROWS = {
          "turns": "  Turns         :",
          "tool calls": "  Tool calls    :",
          "error counts": "  Tool errors   :",
          "token counts": "  Input tokens  :",
          "memory embedding state": "  Memory mode   :",
          "Repository Context aggregate state": "  Repo context  :",
      }

      def _stats_command(self) -> Any:
          return next(cmd for cmd in _COMMANDS if cmd.name == "/stats")

      def _help_groups(self) -> list[str]:
          inner = self._stats_command().help.split("(", 1)[1].rstrip(")")
          return [" ".join(group.split()) for group in inner.split(",")]

      def _docstring_groups(self) -> list[str]:
          doc = _Config._cmd_stats.__doc__
          assert doc is not None
          named = doc.split(":", 1)[1].strip().rstrip(".")
          return [" ".join(group.split()) for group in named.split(",")]

      def _stats_ctx_with_memory(self) -> Any:
          """The `/stats` fixture with live counters so the memory rows print."""
          from agent.memory.services import MemoryCounters

          ctx = _make_stats_ctx(enabled=True, snapshot=None)
          ctx.services_required.memory = MagicMock()
          ctx.services_required.memory.get_counters.return_value = MemoryCounters(
              mode="vector",
              circuit_open=False,
              fts_fallback_count=0,
              embed_skip_count=0,
          )
          return ctx

      def _printed_output(self, capsys: Any) -> str:
          cmd = _Config(self._stats_ctx_with_memory())
          cmd._cmd_stats()
          return capsys.readouterr().out

      def test_help_groups_all_have_printed_rows(self, capsys: Any) -> None:
          out = self._printed_output(capsys)
          for group in self._help_groups():
              marker = self._GROUP_ROWS.get(group)
              assert marker is not None, f"{group!r} is not a printed group"
              assert marker in out, f"{group!r} has no printed row {marker!r}"

      def test_docstring_groups_all_have_printed_rows(self, capsys: Any) -> None:
          out = self._printed_output(capsys)
          for group in self._docstring_groups():
              marker = self._GROUP_ROWS.get(group)
              assert marker is not None, f"{group!r} is not a printed group"
              assert marker in out, f"{group!r} has no printed row {marker!r}"

      def test_no_unprinted_group_is_named(self) -> None:
          texts = [self._stats_command().help, _Config._cmd_stats.__doc__ or ""]
          for text in texts:
              assert "RAG hits" not in text
              assert "cache hits" not in text
  ```

- The class runs after the sibling documents write the new strings; on the pre-change strings it fails on the help group `RAG hits` and on the docstring group `cache hits`, which is the intended failure mode (`AC-4`).
- Correction recorded this cycle: the docstring wraps `Repository Context aggregate state` across source lines, so both group parsers fold the whitespace each group carries (`" ".join(group.split())`) instead of only stripping the ends; a plain strip would leave the wrapped name unmatched against the mapping key.

## Compatibility considerations

- Existing tests are untouched: the `/stats` characterization tests at `:249-282`, `tests/agent/commands/test_command_defs.py:61-63`, `tests/agent/commands/test_command_def_sync.py:82-90`, and the reserved-lines byte-for-byte pin at `tests/agent/commands/test_command_registry_consistency.py:45` stay green without edit (REQ-005).
- The class depends on the sibling documents' strings; running it before they land fails, which is why the three rows form one release unit.

## Security considerations

- N/A: test-only change; the fixture is a `MagicMock` ctx and the read-only accessor path is not exercised with real content, paths, or secret values.

## Rollback considerations

- N/A: revert the commit (three-row release unit); the class is self-contained at the end of the file.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| New contract test | `uv run pytest tests/agent/commands/test_cmd_config_char.py` | Green with the corrected strings; fails on an unprinted group by construction (AC-4) |
| Existing characterization tests | `uv run pytest tests/agent/commands/test_cmd_config_char.py` (unselected) | Green with no test edit (REQ-005) |
| Commands suite | `uv run pytest tests/agent/commands/` | Green (AC-6) |
| Static checks | `uv run ruff format --check tests/agent/commands/test_cmd_config_char.py`, `uv run ruff check tests/agent/commands/test_cmd_config_char.py` | No new findings |
| Type check | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | Clean |
| Architecture | `PYTHONPATH=scripts uv run lint-imports` | 10 kept, 0 broken (test import, no production edge change) |
| Documentation consistency | `uv run python tools/check_docs_consistency.py` | Green, commands domain (T-3) |
| Full gates | `uv run python tools/run_validation_gates.py` | Passes |

## Completion criteria

- The new class fails when the help string or the docstring names a group with no printed row, and passes with the corrected strings (AC-4).
- No cache-hit or RAG-hit group remains named by either string (AC-4).
- No existing test is edited other than this added class and all pass (AC-5).
- The commands suite, the commands-domain documentation check, and the gates are green (AC-6).

## Out of Scope

- The help string (sibling document seq 01) and the docstring (sibling document seq 02).
- Extending `tools/check_docs_consistency.py` (GV-023); the alternative tool branch (`UNK-01`).
- Latency coverage, which belongs to `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`.
- Adding any statistics counter.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-214137 | 20261220-215113 | Decision recorded in the Plan's Design section (`REQ-001`) before this step executes Files: `tests/agent/commands/test_cmd_config_char.py` _COMMANDS import added after the cmd_config import; TestStatsHelpNamesPrintedRows appended after TestStatsRepositoryContextLine; group parsers fold whitespace per the recorded correction. |
| 2 | Add or update tests per Validation plan | Completed | 20261220-215113 | 20261220-215113 | The class is written when the sibling strings land in the same commit Three tie tests appended as written in the corrected class block; no skip, no baseline entry. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-215113 | 20261220-215113 | tests/agent/commands/: 472 passed (19 in this file); release-unit full run pytest+diff-cover Pass. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: test-only change, the documentation row is already correct and is not edited |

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
- **Requirement ID**: `REQ-004` (the contract test ties the help string and the docstring to printed rows)
- **Source issue**: `issues/done/20261220-114228_cmdrev003_stats-help-unprinted-rows.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-131402_cmdrev003_stats-help-unprinted-rows.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-191925
- **Related target files**: `tests/agent/commands/test_cmd_config_char.py`
