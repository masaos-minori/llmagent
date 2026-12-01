# Add an mtime-keyed index cache to the work item viewer

## Priority
Medium

## Summary
Make `tools/view_workitem.py list` (and `trace`) fast on the whole `issues/`, `plans/`, `implementations/` tree, including each `done/` directory, by caching each file's parsed `Item` keyed by file modification time, so that only new or changed files are re-parsed on each call.

## Background
`view_workitem.py list --dir all` is the supported way to search open and archived work items together (`skills/issue-creator/workflow.md` Phase 4 sibling-issue check uses it). `collect()` parses every work item file on every call, then the filters and `--grep` run on the result. `trace` also calls `collect()` over every directory to resolve one lineage.

Evidence (Operationally observed): `uv run python tools/view_workitem.py list --dir all --format json` took about 5 seconds and produced about 11 MB of output on the current tree (measured 2026-12-01). The `done/` directories hold the large majority of files and rarely change.

## Problem
Every search pays the full parse cost of the archive although almost none of it changed since the previous call. The cost recurs in each workflow step that runs the sibling check or a lineage lookup, and it grows with the archive.

## Reason for Change
The cost is paid on every issue, plan, and procedure workflow run and grows monotonically. Fixing it first also gives the follow-up issues (status filters, command consolidation) a fast read path to build on. Not correctness-critical, so not High.

## Implementation Intent
- Keep the cache an internal optimization of the existing `collect()` / `read_item()` path. No new command, no change to any output format or exit code.
- Key each cached `Item` by the file's relative path, modification time, and size. Re-parse only files whose key differs; drop entries for files that no longer exist (archival moves a file from its open directory to `done/`).
- Store the cache outside git tracking (the repository already ignores a `.cache` directory) and treat it as disposable: a missing, unreadable, or schema-mismatched cache is rebuilt silently from the files, never an error.
- Version the cache by a schema number tied to the `Item` fields, so a field added later invalidates stale caches.
- `--grep` keeps reading file text, because it matches body text rather than parsed fields; the cache removes the parse cost, not the read cost for `--grep`.
- Allow bypassing the cache (for example a `--no-cache` flag or an environment variable) so a reader can confirm a result against the files.

## Target Files or Areas
- `tools/view_workitem.py` (`collect`, `read_item`)
- `tools/_workitem_trace.py` (only if `trace` needs the same cached items; otherwise unchanged)
- `tests/tools/test_view_workitem.py`
- `tools/TOOL_DESCRIPTIONS.md` (the `view_workitem.py` rows)
- `.gitignore` (only if the chosen cache location is not already ignored)

## Required Changes
- Add a cache layer under `collect()` that returns the same `Item` values as the current parse.
- Define the cache location, file format (use `orjson`, per `rules/coding.md`), and schema version.
- Write the cache atomically (reuse `tools/_atomic_write.py`) so a concurrent or interrupted run cannot leave a partial file that is later trusted.
- Add the cache bypass option and document it.
- Add tests: cold build equals uncached output; a modified file is re-parsed; an added file appears; a removed or archived file disappears; a corrupt cache and a schema-version mismatch fall back to a full rebuild; the bypass option ignores the cache.
- Update the `view_workitem.py` rows of `tools/TOOL_DESCRIPTIONS.md`.

## Constraints
- Output of `list`, `trace`, and `show` is byte-identical with and without the cache for the same tree.
- `view_workitem.py` stays read-only with respect to work item files and never runs `git`. Writing the cache file is the only write and is limited to the ignored cache location.
- Staleness risk: a file edited within the timestamp resolution of the filesystem could be missed if only mtime were used; the key must include size, and the bypass option must exist.
- Tool changes follow `routing.md` "Adding a new tool" validation (ruff, mypy, bandit, live smoke run, `TOOL_DESCRIPTIONS.md` sync); the behavior-preserving internal change does not by itself require `python-implementation`.

## Acceptance Criteria
- A warm-cache `list --dir all` on the live tree is measurably faster than the cold run; the measured before and after times are recorded in the implementing change.
- Output with the cache and with the bypass option is identical on the live tree for `list --dir all --format json` and for `trace` on at least one issue, one plan, and one procedure.
- Deleting the cache file, corrupting it, or bumping the schema version never produces an error or a different result; the next run rebuilds it.
- The cache file is not tracked by git (`git status` stays clean after a run).
- `uv run python tools/check_tool_descriptions_sync.py`, ruff, mypy, bandit, and the affected tests pass.

## Testing Expectations
- Unit tests in `tests/tools/test_view_workitem.py` for the cases listed under Required Changes, using a temporary `--root` tree.
- A manual smoke run on the live tree comparing cached and bypassed output and timing.
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` (the module may approach its size baseline; if so, put the cache in a separate `tools/_workitem_*.py` helper).

## Documentation Impact
Update the `view_workitem.py` rows of `tools/TOOL_DESCRIPTIONS.md` with the cache behavior, its location, and the bypass option. No `docs/` change is required.

## Out of Scope
- Adding filters, changing output fields, or merging commands (see the sibling issues listed under Dependencies).
- Caching for any tool other than `view_workitem.py`.
- A persistent search index over body text.
- Changing how work item files are written or archived.

## Dependencies
- Related, not blocking: issues/20261201-090709_wkitem002_workitem-viewer-filters.md (adds filters and a multi-file `show` on the same read path); either can land first. If this issue lands first, that issue's new fields must be added to the cache schema version.
- Related, not blocking: issues/20261201-090710_wkitem003_retire-stage-list-show.md (retires `manage_workitem_stage.py list` / `show` in favor of `view_workitem.py`).

## Unresolved Questions
- 不明: the cache location. Assumption: a path under the already ignored `.cache` directory in the repository root. Confirm it is acceptable when several worktrees or sessions share one checkout.
- 不明: whether `--grep` should also be accelerated (for example by caching body text). Assumption: no, out of scope here.
- Assumption: mtime plus size is an acceptable staleness key given the bypass option. Confirm whether a content hash is required.

## AI Implementation Instruction
- Keep the change inside the viewer's read path; do not alter output formats, exit codes, or CLI arguments other than the single bypass option.
- Do not touch work item files, `done/` contents, or other tools.
- If cached and uncached output ever differ on the live tree, stop and report instead of adjusting the comparison.
- Stop and report open questions rather than choosing the cache location silently if it would be tracked by git.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-090708
- **Related target files**: `tools/view_workitem.py`, `tools/_workitem_trace.py`, `tests/tools/test_view_workitem.py`, `tools/TOOL_DESCRIPTIONS.md`, `.gitignore`
