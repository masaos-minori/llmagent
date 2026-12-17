# Give the file servers' output formatter one owner instead of two modules and three copies of the retry warning

## Priority
Medium

## Summary
`scripts/mcp_servers/file/delete_formatter.py` (1901 B) has exactly one production consumer, `delete_service.py`, and it inlines the audit-failure warning string twice, while its sibling `write_formatter.py` already factors the same warning into a helper. Either fold `delete_formatter.py` into `delete_service.py` - which is what `read_service.py` does with its own formatters - or put both formatters in one module that shares the warning helper. Both paths remove a duplicated instruction string that the LLM is told to obey ("do not retry").

## Background
`delete_formatter.py` (1901 B, 52 lines) exposes one class with two static methods:

```python
# scripts/mcp_servers/file/delete_formatter.py:20-54
class DeleteFileFormatter:
    """Format DeleteFileService results as plain text for the LLM."""

    @staticmethod
    def format_file_result(result: DeleteFileResponse) -> str:
        ...
        if not result.deleted:
            return f"Dry-run: {result.path} ({result.file_info})"
        if result.write_outcome == APPLIED_AUDIT_FAILED:
            return (
                f"Deleted: {result.path} "
                f"({APPLIED_AUDIT_FAILED}: audit record not written; do not retry)"
            )
        return f"Deleted: {result.path}"

    @staticmethod
    def format_directory_result(result: DeleteDirectoryResponse) -> str:
        ...
        if result.write_outcome == APPLIED_AUDIT_FAILED:
            return (
                f"Directory deleted: {result.path} "
                f"({APPLIED_AUDIT_FAILED}: audit record not written; do not retry)"
            )
```

Its consumers are complete and small (`rg -n "delete_formatter|DeleteFileFormatter" scripts tests docs tools registry`):
- production: `scripts/mcp_servers/file/delete_service.py:51` (import), `:322` (`fmt_delete_file`), `:336` (`fmt_delete_directory`).
- tests: `tests/mcp_servers/file/test_delete_formatter.py` (4830 B, `"""Characterization tests for mcp_servers.file.delete_formatter - locks the exact plain-text output strings returned to the LLM ..."""` at `:1-5`, import at `:10`, 12 call sites). It carries no `pytestmark`, so the "characterization" label is docstring text, not a marker.
- `tools/check_docstrings_baseline.txt:126` - `mcp_servers/file/delete_formatter.py<TAB>missing separator`.
- No reference in `docs/`, `registry/`, or any other module.

The sibling module already solved the branch once (`scripts/mcp_servers/file/write_formatter.py:24-32`, 2913 B):

```python
def _audit_warning(write_outcome: WriteOutcome | Literal[""]) -> str:
    """The no-auto-retry warning the structured outcome decides.

    Same rule as `DeleteFileFormatter`: `write_outcome` drives the branch and a display
    field never does. A classified failure must not read as a plain success.
    """
    if write_outcome == APPLIED_AUDIT_FAILED:
        return f" ({APPLIED_AUDIT_FAILED}: audit record not written; do not retry)"
    return ""
```

used by four methods (`write_formatter.py:44`, `:54`, `:56`, `:66`, `:76`; call sites `write_service.py:433`, `:447`, `:460`, `:474`). `write_formatter.py:27` cross-references `DeleteFileFormatter` by name, and `tests/mcp_servers/file/test_write_formatter.py:135` repeats that cross-reference, so the two modules are documented as one contract while being maintained as two files.

The warning text itself appears three times in production and seven times in tests (`rg -n "audit record not written; do not retry"`):

| location | form |
|---|---|
| `scripts/mcp_servers/file/write_formatter.py:31` | helper, `" (…)"` with the leading space |
| `scripts/mcp_servers/file/delete_formatter.py:35` | inlined in `format_file_result` |
| `scripts/mcp_servers/file/delete_formatter.py:50` | inlined in `format_directory_result` |
| `tests/mcp_servers/file/test_delete_formatter.py:104,116` | exact-string assertions |
| `tests/mcp_servers/file/test_write_formatter.py:157,171,185,199,213` | exact-string assertions |

The third consumers' layout matters for choosing a home:
- `read_service.py:4` - "ReadFileService dispatch formatters + lazy singleton proxy for file-read-mcp", `:9` - "read_service.py - Dispatch formatters + build_service factory", `:46` - "ReadFileService: business ops + dispatch formatters for the LLM." The read server keeps its formatters inside the service module and has no formatter module.
- `delete_service.py` (15314 B) already imports the constant the formatter needs: `from shared.write_outcome import APPLIED_AUDIT_FAILED` at `:31`, the same import `delete_formatter.py:12` repeats, and its "Dispatch handlers" section is a contiguous block (`:307-345`) containing both call sites.
- `write_service.py` is 18653 B and `delete_service.py` is 15314 B; both are far below the 32768 B gate (`tools/check_module_size.py:43`), and `tools/check_module_size_baseline.txt` is 0 bytes, so none of these modules is baselined.
- Sizes: `delete_formatter.py` 1901, `write_formatter.py` 2913, `delete_models.py` 4917, `write_models.py` 6773. The `file/` package has 19 modules.
(Explicit in code, Confidence: High.)

## Problem
The instruction the LLM is expected to follow after a half-failed write - `applied_audit_failed: audit record not written; do not retry` - is maintained as three separate string literals, and the delete side holds two copies of it inside one class. A wording change (for example softening "do not retry", or adding the audit event id) must be applied in three production places; applying it in two makes one server's failure look like a success to the model that decides whether to retry. The retry decision is not hypothetical: `APPLIED_AUDIT_FAILED` is the value the agent side maps from audit failures (`scripts/agent/tool_result_audit.py:24,90`) and feeds into the loop guard (`tests/agent/test_tool_loop_guard.py:343-347` records `record_no_auto_retry("write_file", {}, APPLIED_AUDIT_FAILED)`), so the flag is wired into retry behavior while its user-facing wording is duplicated.

The duplication is also already visible as an asymmetry: `write_formatter.py` has a helper whose docstring names the delete formatter as the same contract (`:24-28`), and the delete module never uses it. That is the signature of two files drifting, not of two intentional designs.

`delete_formatter.py` is the smaller and more isolated half of the pair: 1901 B, one production consumer, one test consumer, no docs or registry references. Keeping it as its own module buys nothing - the module-size gate it might have been split for is not close (`delete_service.py` 15314 B plus `delete_formatter.py` 1901 B is 17215 B against a 32768 B limit), and `read_service.py` shows the repository's own preferred shape for a server of this size ("dispatch formatters" inside the service module). Meanwhile the pair's documented cross-reference (`write_formatter.py:27`) points at a module that a future reviewer would have to open to understand a rule that is already implemented once.

## Reason for Change
The task this batch works through is consolidating small modules and single-consumer indirections in the MCP server startup path, and this module is the clearest case in `scripts/mcp_servers/file`: the smallest module, the fewest consumers, and a duplicated safety string that the batch's other items (the file exception-handler registration in `issues/20261214-174009_mcpsrvrev009_share-file-exception-registration.md`) already show is a maintenance hazard when one family of servers carries a rule in several places.

## Implementation Intent
Path A (recommended): create one formatter owner for the file family.
1. Add `scripts/mcp_servers/file/formatters.py` containing `WriteFileFormatter`, `DeleteFileFormatter`, and one `_audit_warning()` helper, with the write module's docstring wording extended to cover both servers, and delete both `delete_formatter.py` and `write_formatter.py`. Total content is roughly 4500 B, well under the gate.
2. Update the two imports: `delete_service.py:51` and `write_service.py:34`.
3. Rewrite the two inlined delete branches (`delete_formatter.py:31-36`, `:41-46`) to use the shared helper, preserving the exact rendered strings: the write helper emits `" (…)"` with a leading space, and today's delete strings are produced as `f"Deleted: {result.path} " + f"({…})"`, which renders identically to `f"Deleted: {result.path}{_audit_warning(...)}"`. Verify against `tests/mcp_servers/file/test_delete_formatter.py:104,116` and `tests/mcp_servers/file/test_write_formatter.py:157-213` rather than reasoning about the f-strings.
4. Update the cross-references that name the removed modules: `write_formatter.py:27` becomes a statement about one shared helper, and `tests/mcp_servers/file/test_write_formatter.py:135` and `test_delete_formatter.py:1-5` docstrings are retargeted to the new module. Keep both test modules (they lock different tools); only their imports and docstrings change.

Path B (smaller, if the owner prefers service-local formatters): move `DeleteFileFormatter` into `delete_service.py` next to its "Dispatch handlers" block (`:307-345`), following `read_service.py`'s shape, and have it call a warning helper that is also shared with `write_formatter.py`. Path B requires the shared helper to live somewhere reachable by both (`shared/write_outcome.py` is the natural candidate, since both modules already import `APPLIED_AUDIT_FAILED` from it, at `delete_service.py:31`, `delete_formatter.py:12`, `write_formatter.py:14`) - otherwise the duplicated string survives the merge, which defeats half the purpose.

Record which path was taken. Do not mix them in one commit.

## Target Files or Areas
- `scripts/mcp_servers/file/delete_formatter.py` (deleted under both paths)
- `scripts/mcp_servers/file/write_formatter.py` (deleted under Path A; kept under Path B)
- `scripts/mcp_servers/file/formatters.py` (new under Path A)
- `scripts/mcp_servers/file/delete_service.py` (`:51`, `:307-345`)
- `scripts/mcp_servers/file/write_service.py` (`:34`)
- `scripts/shared/write_outcome.py` (only if Path B's helper is placed there)
- `tests/mcp_servers/file/test_delete_formatter.py` (`:1-10`), `tests/mcp_servers/file/test_write_formatter.py` (`:135`)
- `tools/check_docstrings_baseline.txt:126` (`delete_formatter.py`) and `:135` (`write_formatter.py`), see Constraints

## Required Changes
- `rg -n "delete_formatter" scripts tests docs tools` reports no match after the change.
- The literal `audit record not written; do not retry` appears at most once in `scripts/` (tests keep their assertions).
- Under Path A: `rg -n "class (Write|Delete)FileFormatter" scripts/mcp_servers/file` reports both classes in the same module.

## Constraints
- Every rendered string must stay byte-identical. `tests/mcp_servers/file/test_delete_formatter.py` and `tests/mcp_servers/file/test_write_formatter.py` are characterization tests that compare full strings, including the space before the parenthesis (`test_delete_formatter.py:104,116` assert the trailing `"(applied_audit_failed: audit record not written; do not retry)"` segment). Run them unchanged first.
- Do not change the dry-run branches: `delete_formatter.py:29` (`f"Dry-run: {result.path} ({result.file_info})"`) and `:45` (`f"Dry-run: {result.path} ({result.dir_info})"`) use the `file_info` / `dir_info` display fields, and `delete_formatter.py:26-27` records that the display field is never read for control flow. Preserve that separation; `write_formatter.py:25-28` states the same rule.
- `DeleteFileFormatter` and `WriteFileFormatter` stay `@staticmethod`-style classes with the same public method names: `delete_service.py:322,336` and `write_service.py:433-474` are the only production call sites, and no test patches the formatter object itself.
- Docstring bookkeeping is mandatory and coupled to deletion: `tools/check_docstrings_baseline.txt:126` is the baseline entry for `mcp_servers/file/delete_formatter.py`, and `:135` is the entry for `mcp_servers/file/write_formatter.py`. Deleting a module without deleting its baseline line makes `uv run python tools/check_docstrings.py` fail on a stale entry, and the repository already has stale baseline entries today. Delete the file and its baseline line in the same commit.
- Do not add a new baseline entry: a new `formatters.py` module must satisfy `check_docstrings.py` on its own (summary line plus separator), which the two source modules' docstring shapes (`write_formatter.py:2-8`, `delete_formatter.py:2-8`) already follow in form.
- Keep the `file/` package import-isolation rule recorded at `scripts/mcp_servers/file/__init__.py:4-5` ("Sibling servers must not be imported here: each server process may read only its own config file (config isolation)"): a shared `formatters.py` is imported by the read/write/delete services, not by the package `__init__`, and must not import any config loader.
- Import-linter impact is nil in both directions: the new edges stay inside `mcp_servers` (`mcp_servers.file.* -> mcp_servers.file.*`, and `mcp_servers.file.* -> shared.write_outcome`, which already exists at `delete_service.py:31` and `write_formatter.py:14`). `.importlinter` has no `mcp_servers`-internal contract.
- Do not touch the file servers' exception-handler registration or the `_FastAPIApp` cast while editing these modules: they are separate items (`issues/20261214-174009_mcpsrvrev009_share-file-exception-registration.md`, `issues/20261214-174011_mcpsrvrev011_remove-fastapiapp-cast-shim.md`) and must stay in separate commits.

## Acceptance Criteria
- `rg -n "delete_formatter|write_formatter" scripts` reports no match under Path A, and only `write_formatter` matches under Path B.
- `rg -c "audit record not written; do not retry" scripts/mcp_servers` totals 1 (Path A) or 1 in a shared helper under Path B, and no `scripts/` file other than that helper contains it.
- `uv run pytest tests/mcp_servers/file/test_delete_formatter.py tests/mcp_servers/file/test_write_formatter.py` passes with the assertions unchanged.
- `uv run ruff check scripts`, `uv run mypy scripts` clean, no new suppression; `uv run python tools/check_module_size.py` ALL OK; `uv run python tools/check_docstrings.py` reports no new finding and one fewer stale-prone entry.
- `PYTHONPATH=scripts uv run lint-imports` stays 10 kept / 0 broken.

## Testing Expectations
- Run the two characterization modules first, before editing, to confirm both are green: `uv run pytest tests/mcp_servers/file/test_delete_formatter.py tests/mcp_servers/file/test_write_formatter.py` (neither module carries a `pytestmark`, so select them by path, not by `-m characterization`).
- Then `uv run pytest tests/mcp_servers/file`, then `uv run pytest tests/mcp_servers -k "delete or write or dry_run"` (the dry-run text contract is also covered by `tests/mcp_servers/test_dry_run_contract.py`), then full `uv run pytest`.
- Add one test that the shared helper is the single source of the retry warning: assert the delete and write failure strings both contain the same constant text produced by the helper (for example by comparing `format_file_result(...)` and `format_write_result(...)` suffixes against the helper's return value), so a future re-inlining fails a test. Today no test relates the two strings to each other - each module's tests assert their own copy.
- Confirm the agent side still maps the outcome: `uv run pytest tests/agent/test_tool_result_audit.py tests/agent/test_tool_loop_guard.py` if the shared helper is placed in `shared/write_outcome.py` (Path B).

## Documentation Impact
No document names either formatter module today (`rg -n "delete_formatter|write_formatter" docs` reports no match), so no prose change is required by the move itself. `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` documents the write and delete results' observable text and the "no auto-retry" behavior; if the new module name is mentioned there, run `check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`, and `check_docs_consistency.py --domain agent` for the edited file per `rules/tool-gates.md`, and run `uv run python tools/run_validation_gates.py` before finishing because `scripts/` and possibly `docs/` both change.

## Out of Scope
- The `read_service.py` formatter block (`:4`, `:9`, `:46`) and whether read's formatters should also move into a shared formatter module. The read server has no formatter module today, so it is not a 2 KB consolidation candidate.
- The wording of the retry warning itself, and whether `applied_audit_failed` should carry an audit-event identifier. Consolidating the string does not authorize changing it; a wording change is a contract change to the LLM-facing output and needs its own issue.
- Whether the warning helper belongs in `shared/write_outcome.py` next to the outcome vocabulary (Path B) or in the file package (Path A). Recorded as an open question, not decided here.
- The `file/` module count in general (`file/` has 19 modules; `read_static_helpers.py` 4639 B, `read_security.py` 3985 B, `write_security_validation.py` 3313 B, `delete_tools.py` 3337 B). Only `delete_formatter.py` (1901 B) is under 2 KB in this package.
- The file servers' handler registration (`common.py:217-226`) and auth middleware ordering.

## Dependencies
- Touches `delete_service.py` and `write_service.py`; no other `mcpsrvrev` item edits those two files.
- It must not share a commit with `mcpsrvrev009` (which edits `file/common.py`, `file/read_server.py`, `file/write_server.py`, `file/delete_server.py`) or `mcpsrvrev011` (which edits `file/read_server.py`, `file/write_server.py`, `file/delete_server.py`), even though the file sets partially overlap at the package level: this issue edits the service/formatter layer, those edit the server layer.
- Independent of `mcpsrvrev008` (`scripts/shared/action_result.py`) and `mcpsrvrev017` (the cicd aggregation module).

## Unresolved Questions
- Needs confirmation: Path A (one `file/formatters.py` for both write and delete) or Path B (formatter inside `delete_service.py`, mirroring `read_service.py`). Path A removes the duplicated warning with one helper and one module to maintain; Path B removes a module and follows the read server's existing shape (`不明` which shape the owner wants the `file/` package to converge on).
- Needs confirmation: if Path B is chosen, whether the shared `_audit_warning()` belongs in `shared/write_outcome.py` - which already owns `APPLIED_AUDIT_FAILED` and is imported by both formatter consumers - or stays duplicated per server family (`不明` intended home for user-facing outcome wording; note `scripts/mcp_servers/github/github_service_security.py:264` renders `APPLIED_AUDIT_FAILED` in a third, different form: `f"{APPLIED_AUDIT_FAILED} ({op}): {e}"`).
- Needs confirmation: whether `write_formatter.py` (2913 B) should be merged at all, since it is above the 2 KB threshold this batch uses as a trigger. Merging it is what makes the shared helper possible under Path A (`不明` whether the threshold is a rule or a hint).
- Needs confirmation: whether `tests/mcp_servers/file/test_delete_formatter.py` should keep its own file identity after its subject module disappears, or be folded into the service test module. Its docstring names the module it characterizes (`:3`), so a merge leaves a test module named after a deleted file (`不明` preferred test layout).

## AI Implementation Instruction
Prefer Path A: create `scripts/mcp_servers/file/formatters.py` with both formatter classes and one `_audit_warning()` helper, retarget `delete_service.py:51` and `write_service.py:34`, delete `delete_formatter.py` and `write_formatter.py` together with their `tools/check_docstrings_baseline.txt` lines, and re-run the two characterization modules unchanged. Do not change any rendered string.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-174016
- **Related target files**: `scripts/mcp_servers/file/delete_formatter.py`, `scripts/mcp_servers/file/write_formatter.py`, `scripts/mcp_servers/file/delete_service.py`, `scripts/mcp_servers/file/write_service.py`, `scripts/shared/write_outcome.py`, `tests/mcp_servers/file/test_delete_formatter.py`, `tests/mcp_servers/file/test_write_formatter.py`, `tools/check_docstrings_baseline.txt`
