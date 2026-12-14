# Delete github/formatter.py, whose dry-run wording is not the shipped one

## Priority
Medium

## Summary
`scripts/mcp_servers/github/formatter.py` (335 B) exports `dry_run_preview()`, which formats dry-run output as `"[DRY RUN] The following would be executed:\n..."`. The github server's real dry-run output is a JSON string produced by a different function, and no production module imports `formatter.py`. Delete the module, its test file, and its baseline line.

## Background
`scripts/mcp_servers/github/formatter.py` (335 B, 11 lines) in full:

```python
def dry_run_preview(preview: str) -> str:
    """Wrap a dry-run preview message with a standard prefix."""
    return f"[DRY RUN] The following would be executed:\n{preview}"
```

The shipped github dry-run path (`scripts/mcp_servers/github/github_service_dispatch_writes.py:99-102`, called at `:122` inside `_execute_with_dry_run`):

```python
    @staticmethod
    def _dry_run_preview(preview: str) -> str:
        """Return a JSON dry-run preview response string."""
        return _json_dumps({"preview": preview, "dry_run": True})
```

Two different formats for the same concept: a bracketed human banner versus a machine-readable JSON object.

Importers (`rg -n "github.formatter|from mcp_servers.github.formatter" scripts tests`): only `tests/mcp_servers/github/test_formatter.py:13`. Production importers: zero. The test file's own docstring records the fact: `test_formatter.py:5-6` "dry_run_preview has no existing callers or test coverage (verified via `rg dry_run_preview scripts/` during the 04_refactor.md sweep of this ...)" - it was written to characterize a function nobody calls.

The wording family is an intentional design, which makes the extra format a contradiction rather than a spare: `tests/mcp_servers/test_dry_run_contract.py:5-7` states "The contract is wording-independent - servers express dry-run output in three different styles", and `:26-36` enumerates exactly three styles - `bracket` (`"[DRY RUN] {tool}: no change"`, used by git: `scripts/mcp_servers/git/format_output.py:217,226,260,441`), `prefix` (`"Dry-run: {tool} [no change]"`, used by the file servers), and `json` (the github style, `sorted(GITHUB_WRITE_TOOLS)[0]` paired with `"json"` at `:29`). `tests/mcp_servers/github/test_service_dispatch.py:575` locks the JSON form: `'{"dry_run":true,"preview":"Would update PR #4 in org/repo: ...'`.

No document describes the bracket wording for github (`rg -n "\[DRY RUN\]" docs` returns no match). The `[DRY RUN]` literal appears only in the git formatter, in github's dead `formatter.py`, and in git/github tests.

Baseline entry: `tools/check_docstrings_baseline.txt:150 mcp_servers/github/formatter.py	missing separator`. No entry in `registry/manifests/*.yaml` and no `docs/` reference (`rg -l "github/formatter|github.formatter" docs` returns nothing).
(Explicit in code, Confidence: High.)

## Problem
The module is dead, and it also holds a second, contradictory implementation of a concept the repository has already decided is a three-style family. Its docstring is worse than no docstring: it says "Presentation helpers extracted from service.py" and "formats a dry-run operation preview string", which reads like the github preview wording. A contributor who wants to change github dry-run output finds this module first (its name is the obvious one), edits it, and changes nothing observable.

Its four tests make the dead module look maintained, and one of them asserts the wrong format is "the standard prefix" (`test_formatter.py:20` "Output starts with the fixed '[DRY RUN]' banner line") while the shipped contract test asserts the JSON form for the same tool family. Two tests therefore document incompatible wording for github-mcp.

## Reason for Change
Deletion is the correct resolution rather than consolidation, because the surviving implementation is not in the same package layer: `_dry_run_preview` is a static method on `WriteDispatchOps`, reachable only through the dispatch table that already carries the audit and allowlist guards. Moving `dry_run_preview` into the service would introduce a fourth wording style or duplicate the JSON one, both of which conflict with the recorded three-style contract in `tests/mcp_servers/test_dry_run_contract.py:5-7`. The repository treats unused extracted helpers as deletion candidates (`issues/20261214-141010_mcprev010_fold-shared-signpost-modules.md`, `issues/20261214-174005_mcpsrvrev005_delete-dead-github-common.md`), and this file is the smallest and least ambiguous case in the batch.

## Implementation Intent
- Delete `scripts/mcp_servers/github/formatter.py`.
- Delete `tests/mcp_servers/github/test_formatter.py` (4 tests: `test_wraps_preview_with_standard_prefix`, `test_preserves_multiline_preview_verbatim`, `test_empty_preview`, `test_return_type_is_str`).
- Delete `tools/check_docstrings_baseline.txt:150`.
- Leave `github_service_dispatch_writes.py::_dry_run_preview` untouched, and leave the three-style family in `tests/mcp_servers/test_dry_run_contract.py` untouched.

## Target Files or Areas
- `scripts/mcp_servers/github/formatter.py` (delete)
- `tests/mcp_servers/github/test_formatter.py` (delete)
- `tools/check_docstrings_baseline.txt` (remove line `:150`)

## Required Changes
- `rg -n "\[DRY RUN\] The following would be executed" scripts tests docs` returns no match.
- `rg -n "github.formatter" scripts tests tools docs` returns no match.
- The baseline file no longer names a deleted module.

## Constraints
- Delete the baseline line in the same commit as the file (`tools/check_docstrings.py` fails on a baseline entry whose module is gone).
- Do not change `github_service_dispatch_writes.py:99-102` or `:122`: the JSON wording is the shipped contract and `tests/mcp_servers/github/test_service_dispatch.py:559-632` locks it.
- Do not re-home `dry_run_preview` into `github/` or `file/` - there is no consumer to move it to, and the bracket wording already exists for git in `scripts/mcp_servers/git/format_output.py`.
- Do not edit `tests/mcp_servers/test_dry_run_contract.py`: it is the wording-independent contract and stays the authority on dry-run output.
- `tests/mcp_servers/git/test_git_security_compliance.py:556` and `tests/mcp_servers/git/test_format_output.py:357-911` assert the `[DRY RUN]` prefix for git tools; deleting the github formatter must not change git behavior.

## Acceptance Criteria
- `rg -n "dry_run_preview" scripts tests` reports only `scripts/mcp_servers/github/github_service_dispatch_writes.py:100,122` and the github/cicd test method names that reference the JSON path.
- `rg -n "formatter.py" tools/check_docstrings_baseline.txt` no longer lists `mcp_servers/github/formatter.py`.
- `uv run python tools/check_docstrings.py` reports no new failure; `uv run python tools/check_module_size.py` ALL OK.
- `uv run pytest tests/mcp_servers/github` passes, and `uv run pytest tests/mcp_servers/test_dry_run_contract.py` passes unchanged.

## Testing Expectations
- `uv run pytest tests/mcp_servers/test_dry_run_contract.py` first: it is the contract that the github family's wording is JSON, and it must be unaffected.
- `uv run pytest tests/mcp_servers/github -q` before and after (4 fewer tests, one fewer file), then `uv run pytest tests/mcp_servers`.
- Static gates: `uv run ruff check scripts tests`, `uv run mypy scripts`, `uv run python tools/check_docstrings.py`.

## Documentation Impact
None expected: `docs/22_mcp/*` contains no `[DRY RUN]` wording claim and no reference to `github/formatter.py`. Run the `rules/tool-gates.md` doc gates only if a document is actually edited during implementation.

## Out of Scope
- `scripts/mcp_servers/git/format_output.py`'s bracket wording, which is live and tested.
- The file servers' `Dry-run:` prefix wording.
- The `preview_capability` field set and `ExecutionMode.preview` semantics (`shared/tool_metadata.py:73`, `shared/execution_mode.py`).
- Cicd dry-run wording (`tests/mcp_servers/cicd/test_cicd_mcp_service.py:500,916,937` cover the cicd JSON preview).

## Dependencies
- Independent of other `mcpsrvrev` items. It shares `tools/check_docstrings_baseline.txt` with `mcpsrvrev005` and `mcpsrvrev007`; if those three land together, delete only the intended baseline lines (`:150`, `:159`, `:160-163`) and confirm no unrelated line shifts are removed.

## Unresolved Questions
- Needs confirmation: whether the bracket wording was meant to become the github wording in a plan that was never finished. The test docstring says the function was extracted "from service.py", but the current service uses JSON (`不明` which wording is intended for github; the shipped contract test says JSON).
- Needs confirmation: whether the repository wants a documented list of the three dry-run wordings in `docs/22_mcp/`. Today that family exists only in the test file (`不明` whether documentation is expected).

## AI Implementation Instruction
Delete the module, its test file, and the single baseline line in one commit. Do not merge the function into the service module, and do not touch the cross-family dry-run contract test.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-174006
- **Related target files**: `scripts/mcp_servers/github/formatter.py`, `tests/mcp_servers/github/test_formatter.py`, `scripts/mcp_servers/github/github_service_dispatch_writes.py`, `tests/mcp_servers/test_dry_run_contract.py`, `tools/check_docstrings_baseline.txt`
