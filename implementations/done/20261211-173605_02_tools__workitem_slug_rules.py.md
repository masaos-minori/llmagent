## Goal
Create the one module that owns the Issue filename slug rule, so the generator and the structure checker read the same charset and word cap and cannot drift again (REQ-001 defines the shape, REQ-003 requires one shared module, REQ-004 supplies the checker-side finding builder).

## Scope
**Release unit**: generation-slug

New file only; procedures 03 and 05 wire it into the generator and the checker.

## Assumptions
- The canonical rule text is `skills/issue-creator/SKILL.md` lines 112-128; this module encodes it, it does not replace it (the skill stays Out-of-Scope).
- `tools/generate_workitem.py` already carries the id shape `_ISSUE_ID_RE` (line 107) and the three-part stem `_ISSUE_STEM_RE` (line 106); the new parser mirrors them.
- `tools/generate_issue_batch.py`'s `_SLUG_RE` (line 57) is the four-word form the shared regex must match; its own refusal behavior is unchanged (Plan Reference Files).
- Private `_`-prefixed modules are excluded from the `<verb>_<target>` naming rule (`tools/check_tool_descriptions_sync.py` builds the public set with `if not name.startswith("_")`), but the file still needs the inventory row procedure 06 adds.

## Design decisions
- One strict regex, not a charset regex plus a separate word counter: `[a-z0-9]+(?:[_-][a-z0-9]+){0,3}` counts words structurally, which is why `tools/generate_workitem.py`'s charset-only `_PLAN_SLUG_RE` (line 108) and `tools/generate_issue_batch.py`'s four-word regex diverge today (REQ-003).
- `normalize_issue_slug` (new) returns an empty string instead of raising: `GenerationError` belongs to the generator (REQ-002), and the shared module must not import a CLI tool.
- The finding builder returns the checker's own dict shape (`category`, `file`, `detail`) so procedure 05 can extend its findings list unchanged, matching `tools/_workitem_leftover_rules.py` (its `generated-at-invalid` finding at line 120 is the closest precedent).

## Alternatives considered
- Duplicate the regex in the generator and the checker — rejected: that is how the current divergence arose (Plan Design).
- Import `tools/generate_workitem.py` from the checker — rejected: the checker imports only `tools/_workitem_*` modules (lines 85-106) and pulling in a CLI for one regex inverts that layering.

## Implementation
### Target file
`tools/_workitem_slug_rules.py` (new)

### Procedure
1. Create the module with the sibling docstring convention: the first line is `tools/_workitem_slug_rules.py`, then a short statement of what the module owns and who reads it.
2. Standard-library imports only: `re` and `from pathlib import Path` (new).
3. Declare `ISSUE_SLUG_RE` (new) and `ISSUE_SLUG_MAX_WORDS` (new).
4. Add `normalize_issue_slug` (new), `parse_issue_filename` (new), and `find_filename_slug_findings` (new).
5. No CLI, no `argparse`, no `__main__` block: it is a shared base module read by procedures 03 and 05.

### Method
- `normalize_issue_slug` (new) algorithm: lowercase the stripped title; map every character outside `[a-z0-9]` to `-`; collapse consecutive separators and strip leading and trailing ones; split on `[-_]` and keep the first four words; join with `-`; return the empty string when nothing survives.
- `ISSUE_SLUG_RE` (new) is `re.compile(r"[a-z0-9]+(?:[_-][a-z0-9]+){0,3}")`; `ISSUE_SLUG_MAX_WORDS` (new) is `4`.
- `parse_issue_filename` (new) takes a filename string and returns `(timestamp, id, slug)` or None: split the stem on `_` into three parts; require the 14-digit timestamp, an id matching `(?=[a-z0-9]*[a-z])[a-z0-9]+`, and a non-empty slug.
- `find_filename_slug_findings` (new) takes the document path and the repository root and returns a finding list: empty when the parser returns None or the canonical regex full-matches the slug; otherwise one finding with `category` `filename-slug`, `file` the repository-relative posix path, and `detail` naming the offending slug and the rule.

### Details
- The caller (procedure 05) applies the `kind == "issue"` and not-archived guard; this module does not decide scope, so it stays usable by any caller.
- A trailing `.md` is stripped before parsing. The three-part shape requirement is what keeps plain `20260104-000000_issue.md`-shaped names out of this category; the id-letter requirement (`(?=[a-z0-9]*[a-z])[a-z0-9]+`) is what excludes a sequence id such as the `01` of `{timestamp}_01_risks.md`.
- The module body is roughly 60 lines, far below the 32768-byte tool gate.

## Compatibility considerations
- New file: no existing caller, so no behavior changes until procedures 03 and 05 import it.
- The exported names are the only public surface; both consumers import them, and no name collides with an existing `tools/` symbol.

## Security considerations
N/A: pure string processing over filenames and titles, no I/O beyond reading a filename, no external input.

## Rollback considerations
N/A: delete the file and the two imports procedures 03 and 05 add; nothing else references it.

## Validation plan
`uv run ruff check tools/_workitem_slug_rules.py`; `uv run mypy tools/_workitem_slug_rules.py`; `uv run python -c "import tools._workitem_slug_rules"`; `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`; the fixtures of procedures 01 and 04 are this module's behavior tests. The inventory row is procedure 06, so `uv run python tools/check_tool_descriptions_sync.py` is expected to report the missing row until 06 lands.

## Completion criteria
- The module exists and exports the regex, the cap, the normalizer, the parser, and the finding builder (`REQ-001`, `REQ-003`, `REQ-004`).
- Normalized output always matches the canonical regex, and slugs `tools/generate_issue_batch.py` accepts are accepted unchanged (`AC-1`, `AC-3`).
- The finding builder returns one finding, naming the file, for a dotted or over-long slug and none for a compliant slug (`AC-3`).
- The module size gate reports no violation with an unmodified baseline.

## Out of Scope
- `tools/generate_workitem.py` and `tools/check_workitem_structure.py` (procedures 03 and 05).
- `tools/generate_issue_batch.py` and `skills/issue-creator/SKILL.md`, which stay the authoritative rule text and are read only (Plan Reference Files).
- `tools/check_module_size_tools_baseline.txt` (never edited, REQ-005).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module with the regex, cap, normalizer, parser, and finding builder | Completed | 20261211-181355 | 20261211-181355 | Files: tools/_workitem_slug_rules.py (3181 B, size gate Pass); ruff+mypy+bandit+lint-imports Pass; gates: check_tool_descriptions_sync Fail (expected red until procedure 06), detect_stale_references reports new_target_exists after creation (stale check was clean before creating the file) |
| 2 | Run ruff, mypy, the import smoke test, and the tools size gate | Completed | 20261211-181355 | 20261211-181355 | Files: tools/_workitem_slug_rules.py (3181 B, size gate Pass); ruff+mypy+bandit+lint-imports Pass; gates: check_tool_descriptions_sync Fail (expected red until procedure 06), detect_stale_references reports new_target_exists after creation (stale check was clean before creating the file) |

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
- **Requirement ID**: `REQ-001` (canonical slug shape), `REQ-003` (one shared rule module), `REQ-004` (checker finding builder)
- **Source issue**: issues/20261211-104220_toolslug001_validate-issue-filename-slugs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-171702_toolslug001_validate-issue-filename-slugs.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-173605
- **Related target files**: `tools/_workitem_slug_rules.py`
