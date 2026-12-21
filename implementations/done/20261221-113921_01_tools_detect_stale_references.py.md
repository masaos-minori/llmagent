## Goal

- Make `tools/detect_stale_references.py` capture backtick path and symbol spans on a single line only, guard the existence-check paths against unusable names, and keep the file at or under its recorded 43072 B size ceiling (Plan REQ-001, REQ-002, REQ-003, REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Verified at HEAD `d4342e9ef`: the capture classes of `_TARGET_FILE_RE` (line 151), the section pattern (line 155), and the scoped-path pattern (line 234) each let a span cross a newline; `_SYMBOL_RE` at line 77 already excludes whitespace and is unchanged; the file is exactly 43072 B, equal to the ceiling recorded at `tools/check_module_size_tools_baseline.txt:6`.
- The misfire and its filesystem reach were reproduced under `/tmp/opencode` at HEAD `6177a79e2` (Plan Background): the long-span scratch document reported a `source_missing` finding and exit 1 there; the `OSError` shape of the original report remains unexplained (Plan UNK-01) and is closed by construction here.
- The overlap report for this Plan finds no shared target file (`tools/check_plan_target_overlaps.py` run at Step 2 of this cycle).

## Design decisions

- Tighten the capture classes at their definition sites (lines 151, 155, 234) rather than post-filtering matches after the fact: the patterns are the only source of cross-line spans (Plan Design, REQ-001).
- Guard unusable names before any filesystem call (Plan Design): the 255-byte check and its shortened detail live in the document-parsing code (lines 600-607 and 703-704), and the `_load_scoped_source` block (lines 311-315) is wrapped in a broad not-found handler as defense in depth. A new tiny module-level constant and helper (below, both marked (new)) carry the shared threshold and shortened text so the two guard sites stay identical.
- Pay the size budget inside the touched code only: compress the docstring of `_load_scoped_source` (lines 298-307) and the extraction comment (line 587) (Plan REQ-004; `rules/tool-gates.md:22` records the tools baseline as shrink-only, so the baseline row is not raised). Deviation applied at implementation: the cited docstring compression alone left the file at 43305 B, so the remaining redundant narration comments inside the same method block (extraction and per-check "Check ..." comments) were also dropped as the same comment-only category; final size 43027 B, size gate exit 0.

## Alternatives considered

- Raise the baseline row instead of tightening text: rejected — the tools baseline is shrink-only per the recorded gate policy, and Plan precedent corrected the row for this file only when the recorded size itself was wrong (`tools/check_module_size_tools_baseline.txt:6` currently matches the file).
- Only wrap `_load_scoped_source` in `except (OSError, ValueError)` without the length guard: rejected — it would still probe `exists()` and `rglob()` with multi-hundred-byte garbage names, which the Issue's Required Changes explicitly forbid.

## Implementation
### Target file
`tools/detect_stale_references.py`

### Procedure
1. Single-line capture classes (REQ-001): at line 151 the pattern `_TARGET_FILE_RE` currently reads `` `(/[^`]+)` ``; change its capture class to exclude the newline character as well: `` `(/[^`\n]+)` ``. At line 155 the section pattern `_TARGET_FILE_SECTION_RE` captures with `([^`]+)`; change it to `([^`\n]+)`. At line 234 `_SCOPED_PATH_RE` ends with `(?:::[^`]*)?`; change the trailing class to `(?:::[^`\n]*)?`.
2. Length guard (REQ-002): add the module constant `_MAX_NAME_BYTES` (new) with value 255 and the helper `_overlong_name_detail` (new) that returns the first 40 characters of a name plus a three-dot ellipsis marker. Before the target-file existence branch (`source_path.exists()` at line 604) and before the companion existence branch (`source_path.exists()` at line 703), check whether the captured path's final component exceeds `_MAX_NAME_BYTES` (new) in UTF-8 bytes; when it does, record a `source_missing` mismatch whose detail names the shortened text and return without any `exists()` or `rglob()` call.
3. Broad not-found guard (REQ-002): wrap the exists/rglob/read block of `_load_scoped_source` (the block starting at the `candidate.exists()` check on line 311 and ending with the file read near line 320) in `except (OSError, ValueError)` treated as not-found: cache the path as None and return None.
4. Size budget (REQ-004): tighten the multi-line docstring of `_load_scoped_source` (lines 298-307) to a shorter form that keeps the basename-fallback and ambiguity rules, and shorten or drop the trailing extraction comment at line 587, then confirm with `wc -c` that the file is at or under 43072 B and that the tools size gate exits 0.
5. Scratch verification (AC-001, AC-002): re-run the two scratch documents under `/tmp/opencode` (never inside the repository tree): the misfire document must exit 0 with no finding; the long-span document must exit 1 with one `source_missing` finding naming the shortened text and no traceback.

### Method
- The name check uses the byte length of the final path component, matching the Linux NAME_MAX reasoning in the Plan Assumptions; 255 is compared with `>`, so a 255-byte name is still probed as before. Deviation applied at implementation: the helper takes the component with `path.rsplit("/", 1)[-1]` instead of `PurePosixPath(path).name` — identical for the slash-separated citations these patterns capture, and it avoids constructing a Path that raises on embedded NUL bytes.
- The guard returns a result containing the mismatch, exactly like the existing not-exists branch, so exit-code behavior is untouched (REQ-003).
- Keep the first-seen single-match semantics: the guard changes only how unusable names are reported, not which span is considered. The 255 threshold is the module constant added in Procedure step 2.

### Details
- `_load_scoped_source` is defined at `tools/detect_stale_references.py:292`; the docstring to tighten is lines 298-307; the filesystem fallback begins at the `candidate.exists()` check at line 311 and the basename search (`source_dir.rglob`) is at line 315.
- The fallback target extraction is at `tools/detect_stale_references.py:583-591` (report point at `:604-607`); the companion check reports `source_missing` at `:703-704`.
- `_SYMBOL_RE` at line 77 stays unchanged (already line-safe).
- Expected size movement: pattern edits add 6 bytes, the guards roughly 150 B, the docstring and comment tightening recover more than that; the binding check is `wc -c` plus the size gate, not the estimate.

## Compatibility considerations

- Exit codes and the `source_missing` / `Not available` vocabulary are unchanged (REQ-003); a genuine single-line missing path still reports exactly as today.
- Behavior-preservation risk recorded in the Plan (single-line fix loses accidental cross-line fallback matches): the fast gate on the current tree runs clean, so no live procedure document relies on a cross-line target match.
- Observed at implementation: a mispair confined to a single line (`` word`/ text) words `path` ``) still produces a `source_missing` finding, because a legitimate single-line `` `/(path` `` citation has the identical span shape and the pattern-level fix cannot distinguish them. The Issue's Required Changes (single-line classes, guarded existence checks) are met; AC-001 pins the Issue's cross-line shape, which no longer misfires.
- The gate row for this tool (`rules/tool-gates.md`) is not edited; the tool keeps its invocation.

## Security considerations

- N/A: parsing and reporting change; no secrets, network, or production access. Scratch documents stay under `/tmp/opencode`.

## Rollback considerations

- `git revert` of the implementing commit restores the patterns, guards, and docstring; no state migrates.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tools/detect_stale_references.py` | Unit (via the tests row document) | `uv run pytest tests/tools/test_detect_stale_references.py -m "not integration and not production_paths_allowed"` | All existing tests plus the 5 new ones pass |
| `tools/detect_stale_references.py` | Scratch reproduction | `uv run python tools/detect_stale_references.py /tmp/opencode/stalebt_repro.md --source-dir scripts --no-siblings` and the long-span document | Misfire document exits 0 with no finding; long-span document exits 1 with a shortened `source_missing` detail and no traceback (AC-001, AC-002) |
| `tools/detect_stale_references.py` | Size gate | `wc -c tools/detect_stale_references.py`; `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | At or under 43072 B; exit 0 with no baseline edit (AC-004) |
| Whole repository | Fast gate | `uv run python tools/run_validation_gates.py` | Same selections and Pass as the pre-change run |

## Completion criteria

- Cross-line backtick spans are no longer captured; an over-long name is reported as a shortened `source_missing` finding without a filesystem probe; genuine missing single-line paths still report with exit 1; the file stays at or under 43072 B and all gates pass (Plan AC-001..AC-004).

## Out of Scope

- The five new companion tests (the tests row document). The six copy-scan sites listed in the Plan REQ-005 (report-only there; one retires under the procaid001 decision). Changing which constructs the detector checks (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261221-153024 | 20261221-153024 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261221-153024 | 20261221-153024 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261221-153024 | 20261221-153024 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Plan: documentation N/A; docstring note shipped in the tool change |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001 (single-line patterns), REQ-002 (guarded existence checks), REQ-003 (preserved behavior and exit codes), REQ-004 (size ceiling)
- **Source issue**: issues/20261220-122354_stalebt001_stale-backtick-span.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-074945_stalebt001_stale-backtick-span.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-113921
- **Related target files**: `tools/detect_stale_references.py`
