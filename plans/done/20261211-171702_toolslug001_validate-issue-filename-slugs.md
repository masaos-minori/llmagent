## Goal
- Make a generated Issue filename satisfy the `skills/issue-creator/SKILL.md` slug rule at the moment it is written, instead of two phases later: `tools/generate_workitem.py` normalizes the title into a slug matching `[a-z0-9]+(?:[_-][a-z0-9]+){0,3}` (charset, four-word cap, never empty) and `tools/check_workitem_structure.py` reports a non-archived `issues/` filename whose slug breaks that rule as a `filename-slug` finding.

## Priority
Low

## Scope
- **In-Scope**: normalize the slug in `slugify_title` (drop characters outside `[a-z0-9_-]`, collapse and strip separators, cap at four words); refuse an empty slug before any write; add one shared rule module holding the canonical slug rule and the finding builder; wire the `filename-slug` finding into the structure checker for non-archived `issues/` documents only; fixtures for a dotted title, a long title, an empty result, and the checker cases; state the behavior in the `tools/TOOL_DESCRIPTIONS.md` rows and add the new module's row.
- **Out-of-Scope**: renaming any existing Issue, Plan, or procedure file, including archived files with older slugs; changing the rule text in `skills/issue-creator/SKILL.md`; `tools/generate_issue_batch.py` and its already-strict `_SLUG_RE`; `slugify_target_file_path` and the dot-preserving `_NON_PATH_SLUG_RE` behavior (see UNK-02); any new category for archived documents; `docs/*.md` content.
- **Dependencies**: N/A: none open. No active Plan has `tools/generate_workitem.py`, `tools/check_workitem_structure.py`, or either test module as a target row (`uv run python -m tools.check_plan_target_overlaps` exit 0, "No findings", checked in Step 3). Two open Issues (ids `issuecite001` and `sizebase001`) will later touch the same checker family or its baselines, so this Plan is intended to be frozen and implemented before their Plans are written; that is a sequencing note by id, not a dependency.
  - **Depends on**: N/A: no dependency on another Plan or Issue

## Background
- `slugify_title` is `title.strip().lower().replace(" ", "-")` (`tools/generate_workitem.py` lines 171-173). Its only call site is `issue_output_path` (line 183), reached from `--kind issue` (line 433). Punctuation, dots, commas, and any word count pass through into the filename.
- The rule that the generated name must satisfy is written only as prose in `skills/issue-creator/SKILL.md` lines 123-126: lowercase, `[a-z0-9_-]+`, at most four words, articles and filler dropped, and an English slug when the title has no ASCII words.
- The only enforcement today sits two phases later: `slug_from_issue_filename` refuses a slug outside `_PLAN_SLUG_RE` (`[a-z0-9_-]+`, `tools/generate_workitem.py` lines 108 and 197-204), so a bad Issue filename surfaces when `issue-to-plan` generates the Plan, and the author must rename and re-run. `tools/generate_issue_batch.py` already enforces the rule for batch specs with its own regex `_SLUG_RE = [a-z0-9]+(?:[_-][a-z0-9]+){0,3}` (line 57, refused in `_validated_block`, lines 119-123), so the gap is the single-issue path.
- `tools/check_workitem_structure.py` reads no part of a filename: its findings are content rules (`template-leftover`, `status-value`, `plain-path-citation`, `first-line-not-heading`, `generated-at-invalid`, `archived-status`), wired in `collect_single_file_findings` (lines 274-291) and `collect_findings` (lines 300-321). No `filename-slug` category exists (checked in Step 2).
- Measured in Step 3: `issues/` holds 14 active documents and all 14 slugs already match the four-word strict form; `issues/done/` holds 1972 documents and 1029 of them would not (dotted, comma-bearing, or over-long slugs such as `20260927-075253_agent003_agent.config_builders-missing-sys-attribute-breaks-removed-key-tests.md`). The new finding is therefore scoped to active documents so the archived history stays silent (checked in Step 3).
- The Issue's two 2026-12-11 bad-slug files are `Operationally observed` and cannot be confirmed from history: `git log --diff-filter=A --since=2026-12-10 -- issues/` adds 20 files, none with a `.` in the slug or more than four words, and the only renames in `issues/` are the archival moves into `issues/done/`. The hand renames happened before the files were committed. Every code-level claim in the Issue was confirmed against source (Step 2).

## Problem
A generated Issue can carry a filename that makes the next phase report `Blocked`, because a Plan slug derived from it must match `[a-z0-9_-]+`. The author learns it after the Issue is filed, and the structure checker that is supposed to catch malformed work items says nothing about the filename.

## Reason for Change
The failure appears two phases later and costs a rename plus a re-run of both the Issue filing and the Plan scaffold. The rule is already written in the skill; only enforcement is missing. Fourteen active Issues are already compliant, so the fix can land now with no corpus fallout.

## Implementation Intent
Put the rule in code once: a small shared module under `tools/` that encodes the canonical slug regex, the four-word cap, the normalization, the three-part filename parser, and the finding builder. `tools/generate_workitem.py` calls the normalization before it builds a path and refuses an empty result; `tools/check_workitem_structure.py` calls the finding builder under the condition that already limits the issue header rules to non-archived Issue documents. Both tools stay thin, which matters because `tools/generate_workitem.py` sits 4709 bytes below the size gate.

## Requirements
- `REQ-001`: `slugify_title` MUST return a slug matching `[a-z0-9]+(?:[_-][a-z0-9]+){0,3}`: lowercase, every character outside `[a-z0-9]` mapped to a separator, consecutive and leading or trailing separators collapsed, and at most four words by truncating the words after the fourth. The full title stays in the document's H1.
- `REQ-002`: A title that normalizes to an empty slug MUST raise `GenerationError` (non-zero exit, nothing written) with a message that names the rule and points at `skills/issue-creator/SKILL.md`'s English-slug instruction.
- `REQ-003`: The rule MUST live in one module that both the generator and the checker import, and its charset and word cap MUST be the same semantics `tools/generate_issue_batch.py` already enforces, so the two paths cannot drift again.
- `REQ-004`: `tools/check_workitem_structure.py` MUST report a `filename-slug` finding, with the file path, for a non-archived document under `issues/` whose filename parses as `{timestamp}_{id}_{slug}` with an id matching `(?=[a-z0-9]*[a-z])[a-z0-9]+` and a slug outside the rule. Documents under `issues/done/`, the `unknowns` and `risks` companion names, and filenames with no id segment MUST NOT be reported.
- `REQ-005`: `tools/generate_workitem.py` and `tools/check_workitem_structure.py` MUST stay below the 32768-byte gate, the normalization and finding body MUST NOT be added inline to either file, and `tools/check_module_size_tools_baseline.txt` MUST NOT be edited. `wc -c` is recorded before and after.
- `REQ-006`: Each new behavior MUST have a fixture that fails before the fix and passes after it, and no existing fixture or assertion in either test module may change meaning.
- `REQ-007`: `tools/TOOL_DESCRIPTIONS.md` MUST carry a row for the new shared module and MUST state the normalization in the `generate_workitem.py` row and the new category in the `check_workitem_structure.py` row.

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8's Implementation Target Files Validation
passed for all six rows — see `rules/workflow-lifecycle.md` Implementation Target Files
Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/tools/test_generate_workitem.py` | Add fixtures for a title carrying punctuation (`Fix the 0.05 gap, now!`), a six-word title, and a title with no ASCII word, asserting the resulting filename slug or the refusal | No fixture pins generation-side slug shape: the module's Issue fixtures use ASCII titles of three or four words (`--title "Fix the Thing"`, line 152) and the refusal fixtures cover the plan-slug derivation only (lines 349-353) | REQ-001, REQ-002, REQ-006; AC-1, AC-2, AC-6 | `slugify_title` (`tools/generate_workitem.py` lines 171-173) passes punctuation and word count through unchanged; measured in Step 3: this module's 9 timestamped fixture names are all compliant (checked in Step 3) | `tests/tools/test_generate_workitem.py` | Verified |
| `tools/_workitem_slug_rules.py` | Create the shared rule module: the canonical slug regex, the four-word cap, `normalize_issue_slug`, the three-part Issue filename parser, and the `filename-slug` finding builder | New file. The rule exists only as prose in the skill and as two different regexes elsewhere (`tools/generate_workitem.py` line 108 charset-only, `tools/generate_issue_batch.py` line 57 four-word); the single-issue generator enforces neither | REQ-001, REQ-003, REQ-004; AC-1, AC-3, AC-4 | `tools/check_workitem_structure.py` imports only `tools/_workitem_*` modules (lines 85-106), and `tools/_workitem_fields.py`'s docstring records the precedent of one module holding one format (checked in Step 3) | `tests/tools/test_generate_workitem.py`, `tests/tools/test_check_workitem_structure.py` | Verified |
| `tools/generate_workitem.py` | Make `slugify_title` delegate to `normalize_issue_slug` and raise `GenerationError` on an empty slug; keep `issue_output_path`, `slugify_target_file_path`, `_PLAN_SLUG_RE`, and every CLI flag signature unchanged | Generation is the only place a free-form title reaches a filename, and it applies no rule today | REQ-001, REQ-002, REQ-005; AC-1, AC-2, AC-5 | `slugify_title` (lines 171-173), its single call site `issue_output_path` (line 183), the `--kind issue` path (line 433); size 28059 bytes against `DEFAULT_LIMIT = 32768` (`tools/check_module_size.py` line 43), headroom 4709 bytes, no baseline row (checked in Step 3) | `tests/tools/test_generate_workitem.py` | Verified |
| `tests/tools/test_check_workitem_structure.py` | Add fixtures under `issues/` for a dotted slug and a five-word slug (each reported with its path), the same names under `issues/done/` (not reported), a compliant three-part name (not reported), and an `unknowns` companion name (not reported) | No fixture in the module asserts anything about a filename today; every fixture asserts a content finding | REQ-004, REQ-006; AC-3, AC-4, AC-6 | measured in Step 3: the module's 26 timestamped fixture names are all `20260104-0000NN_issue.md`-shaped, none parses as `{timestamp}_{id}_{slug}` with a letter-bearing id, so no existing `len(findings)` or exit-code assertion changes (checked in Step 3) | `tests/tools/test_check_workitem_structure.py` | Verified |
| `tools/check_workitem_structure.py` | Call the shared finding builder in `collect_single_file_findings` and `collect_findings`, guarded by the same `kind == "issue"` and `not _is_archived` condition that already guards `find_issue_header_findings` | The checker never inspects a filename: its docstring (lines 5-66) and both collection paths list content rules only | REQ-004, REQ-005; AC-3, AC-4, AC-5 | `collect_single_file_findings` lines 274-291 and `collect_findings` lines 300-321; size 18183 bytes, headroom 14585 bytes, no baseline row (checked in Step 3) | `tests/tools/test_check_workitem_structure.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Add the row for `tools/_workitem_slug_rules.py` and extend the `generate_workitem.py` row with the normalization and the `tools/check_workitem_structure.py` row with the `filename-slug` category | `tools/check_tool_descriptions_sync.py` verifies the doc lists every `tools/*.py` file (its docstring line 2), and the checker row already enumerates its finding categories | REQ-007; AC-7 | the checker row (line 174) lists `template-leftover`, `status-value`, `plain-path-citation`, `first-line-not-heading`, and `generated-at-invalid`; the generator row (line 302) names the naming convention; churn 138 commits in 30 days (checked in Step 3) | N/A: documentation-only | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/generate_issue_batch.py` | It imports `issue_output_path` (line 49) and calls it with a slug its own `_SLUG_RE` (line 57) already validated (line 147); read to confirm the new normalization is a no-op on its compliant slugs | REQ-003 |
| `tests/tools/test_generate_issue_batch.py` | Its AC-1 fixtures assert that a batch slug over four words or with uppercase letters exits 2 (lines 164-187); read to confirm that refusal behavior stays as documented | REQ-003, REQ-006 |
| `tests/tools/test_generate_repeated_procedures.py` | It imports `tools.generate_workitem` and asserts procedure filenames built by `slugify_target_file_path`, which this Plan does not change | REQ-003 |
| `tools/_workitem_leftover_rules.py` | Holds `find_issue_header_findings` and `find_issue_leftover_findings`, the non-archived Issue rule group the new finding sits beside; read to match its finding-dict shape (`category`, `file`, `detail`) | REQ-004 |
| `tools/_workitem_companion_kinds.py` | Its `companion_kind` resolves `issues/{timestamp}[_{seq}]_unknowns.md` and `_risks.md` to their own kinds, which is what keeps those names out of the new finding | REQ-004 |
| `skills/issue-creator/SKILL.md` | Lines 112-128 are the canonical rule the new module encodes, including the English-slug instruction an author follows when a title has no ASCII word; Out-of-Scope to edit | REQ-001, REQ-002 |
| `tools/check_module_size.py` | `DEFAULT_LIMIT = 32768` (line 43), the ceiling REQ-005 measures against | REQ-005 |
| `tools/check_module_size_tools_baseline.txt` | Grandfathered ceilings for seven `tools/` modules; read to confirm neither target file has a row, never edited | REQ-005 |
| `deploy/deploy.sh` | The rsync facts behind the `deploy.sh Impact` column: `tests/` is copied to `/opt/llm/tests` (lines 203-208), `tools/` is not | Affected areas |

## Acceptance Criteria
- AC-1 (REQ-001): `uv run python tools/generate_workitem.py --kind issue --id ts002 --title "Fix the 0.05 gap, now!"` writes a file whose slug matches `[a-z0-9]+(?:[_-][a-z0-9]+){0,3}` with at most four words, and the document H1 still carries the full title.
- AC-2 (REQ-002): a title with no ASCII word exits non-zero with a `GenerationError` naming the rule and writes no file (`--dry-run` shows the intended path).
- AC-3 (REQ-004): `uv run python tools/check_workitem_structure.py --file <path>` reports a `filename-slug` finding naming the file for a dotted slug and for a five-word slug under `issues/`; the same names under `issues/done/` produce no finding.
- AC-4 (REQ-004): `uv run python tools/check_workitem_structure.py` on the live corpus exits 0. Measured: 14 of 14 active slugs satisfy the rule, 1029 of 1972 archived slugs do not, and archived documents are not checked.
- AC-5 (REQ-005): `wc -c tools/generate_workitem.py` and `wc -c tools/check_workitem_structure.py` are each below 32768 after the change, and `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` reports no new violation with an unmodified baseline.
- AC-6 (REQ-006): every new fixture fails before its fix and passes after it, and `uv run pytest tests/tools/ -q` is green, including the untouched fixtures of both modules.
- AC-7 (REQ-007): `uv run python tools/check_tool_descriptions_sync.py` exits 0 with the new module row present and the two behavior rows updated.

## Tests
- `REQ-001`, `REQ-002`: fixtures in `tests/tools/test_generate_workitem.py` for a punctuated title, a six-word title, and a title with no ASCII word, each with the compliant slug or the refusal as the expected result.
- `REQ-004`: fixtures in `tests/tools/test_check_workitem_structure.py` for the dotted slug, the five-word slug, the archived counterpart, a compliant name, an `unknowns` companion name, and the module's existing `20260104-0000NN_issue.md`-shaped fixture names, which must keep producing no `filename-slug` finding.
- `REQ-003`: one fixture asserts that the shared regex accepts the same slug strings `tools/generate_issue_batch.py` accepts, so the two paths cannot drift.
- Mutation check: revert the normalization and confirm the generator fixtures fail; revert the checker wiring and confirm the checker fixtures fail; revert the four-word cap alone and confirm the long-title fixtures fail.

## Documentation Impact
N/A for `docs/*.md`: no file under `docs/` names `generate_workitem.py` or the structure checker's slug or category behavior (the Step 3 search for `generate_workitem` in `docs/` returned no match), so no `docs/00_index.md` task-scope row applies. `tools/` has its own inventory document, and REQ-007 updates the three rows of `tools/TOOL_DESCRIPTIONS.md` that name this behavior.

## Assumptions
- Truncation at four words is the adopted behavior, the Issue's own recommendation and the option the owner instruction in `memo1.md` directs; the full title stays in the H1, so no information is lost. The alternative (refusing a longer title, which `tools/generate_issue_batch.py` does for its hand-written specs) is rejected for the single-issue path because `--title` is free-form prose.
- A slug "word" is a maximal `[a-z0-9]` run separated by `-` or `_`, which is exactly what `tools/generate_issue_batch.py`'s `_SLUG_RE` (line 57) counts, so "at most four words" means the strict form `[a-z0-9]+(?:[_-][a-z0-9]+){0,3}` rather than a permissive charset plus a separate counter.
- Dropping articles and filler words stays an authoring rule: a tool can cap and clean a slug but cannot judge which words are filler, so the checker enforces charset and count only and the skill text remains the authority for wording.
- The new finding inspects only filenames that parse as `{timestamp}_{id}_{slug}` with an id matching `(?=[a-z0-9]*[a-z])[a-z0-9]+` (`tools/generate_workitem.py` line 107); a name with no id segment is not a slug violation and stays out of this category.
- `tools/_workitem_slug_rules.py` is exempt from the `<verb>_<target>` naming rule because private modules are excluded from it (`tools/check_tool_descriptions_sync.py` line 99), but it still requires an inventory row.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the checker should also report an `issues/` filename that does not parse as `{timestamp}_{id}_{slug}` at all (a hand-named `notes.md`) | No category or rule text covers such a name, and none of the 14 active issues has one | Keep it out of this Plan's scope; file a follow-up Issue if such a name actually appears in `issues/` | False |
| UNK-02 | Whether `slugify_target_file_path` should use the same strict charset, closing the divergence its own test records | `tests/tools/test_generate_workitem.py` lines 182-191 note that `_NON_PATH_SLUG_RE` (line 104) keeps `.` in procedure slugs and label the finding "not fixed here"; no decision is recorded anywhere | Leave as Out-of-Scope here; open a separate Issue if a procedure filename causes a real failure | False |
| UNK-03 | Whether a title with no ASCII word should be transliterated into a slug instead of refused | `skills/issue-creator/SKILL.md` lines 125-126 tell the author to write an English slug, but no tool behavior enforces or automates it | Refuse with a message naming that instruction (REQ-002); revisit if a real non-ASCII Issue appears | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/tools/test_generate_workitem.py` | Modify | Low: fixtures for one generator module | 0 | High (100% single author) | not applicable (rsynced) |
| `tools/_workitem_slug_rules.py` | Create | Medium: shared by the generator and the checker family | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `tools/generate_workitem.py` | Modify | Medium: every work-item scaffold and the batch tool depend on it | 1 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_workitem_structure.py` | Modify | Low: fixtures for one checker | 13 | High (100% single author) | not applicable (rsynced) |
| `tools/check_workitem_structure.py` | Modify | Medium: a pre-commit hook, a validation gate, and four tools run it as a subprocess | 11 | High (100% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: inventory documentation, but the highest-churn file here | 138 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path B (six target rows: the Issue's four plus the shared rule module and the tool inventory row), decided in Step 3. The criterion is the more-than-three-file count; the change is also runtime-facing because it alters filenames a CLI writes.
- Normalization algorithm (`normalize_issue_slug`): lowercase the trimmed title; map every character outside `[a-z0-9]` to `-`; collapse consecutive separators and strip leading and trailing ones; split on `[-_]` and keep the first four words; join with `-`; refuse an empty result. The result always matches `[a-z0-9]+(?:[_-][a-z0-9]+){0,3}`, the shape `tools/generate_issue_batch.py`'s `_SLUG_RE` (line 57) already enforces, which is why one regex, not a charset regex plus a counter, is the canonical rule (REQ-003).
- Design decision, truncation versus refusal for a long title: truncation is adopted (the Issue's proposal, and the owner instruction in `memo1.md` says to proceed with the recommended option). Alternatives considered: refuse any title whose slug exceeds four words — matching the batch tool — rejected because `--title` is prose the author writes at the command line, and refusing would move the failure into an inconvenient place for the common case; keep every word and let the checker report it — rejected because the Issue's stated cost is the two-phase delay. Compatibility impact: `tools/generate_issue_batch.py` keeps refusing, because its spec slugs are hand-written and already validated before `issue_output_path` is called; the divergence is stated in both `tools/TOOL_DESCRIPTIONS.md` rows (REQ-007).
- Design decision, where the rule lives: a new `tools/_workitem_slug_rules.py`. Alternatives considered: duplicate the regex in the generator and the checker — rejected, that is how the current two-regex divergence arose; import `tools/generate_workitem.py` from the checker — rejected, the checker imports only `tools/_workitem_*` modules today (lines 85-106) and pulling in a CLI tool for one regex inverts that layering. The new module follows the `tools/_workitem_fields.py` precedent: one module owns one work-item format, both writers and checkers read it.
- Checker scope: the finding fires only for a non-archived document under `issues/` whose name parses as three parts with a letter-bearing id, reusing the `kind == "issue"` and `not _is_archived` guard that already limits `find_issue_header_findings` (lines 280-283 and 306-311). `unknowns` and `risks` companion names never reach the `issue` kind because `companion_kind` resolves them first (`tools/_workitem_companion_kinds.py`). Evidence for the scope choice: 14 of 14 active slugs comply and 1029 of 1972 archived ones do not, so a rule that also read `issues/done/` would report a thousand findings for history the Issue forbids touching (checked in Step 3).
- Consumer scan (`uv run python tools/scan_change_consumers.py --seed slugify_title` and `--seed issue_output_path`): `slugify_title` has one direct consumer, `tools/generate_workitem.py` itself (target row 3). `issue_output_path` adds `tools/generate_issue_batch.py` (line 49 and 147): `not affected: its own `_SLUG_RE` validated the slug first, so normalization is idempotent on it` (reference row). `patch-or-import` candidates `tests/tools/test_generate_issue_batch.py` and `tests/tools/test_generate_repeated_procedures.py`: `not affected: the first asserts batch refusal, the second asserts procedure slugs from `slugify_target_file_path`, unchanged here` (reference rows). Testmon state line reported `used` (`.testmondata` 2.3 days old) for all three test modules.
- Predictable fallout check: module size measured in Step 3 — `tools/generate_workitem.py` 28059 B (headroom 4709) and `tools/check_workitem_structure.py` 18183 B (headroom 14585), neither baselined, neither needs a split row because the new body lives in the shared module (REQ-005). Skill size: `N/A: no covered instruction file gains text` — `skills/issue-creator/SKILL.md` is Out-of-Scope. Pinned counts: searched `tests/` for pins on the checker's category set and on slug shape — no test pins the category list; the checker module's `len(findings) == 1` and exit-code assertions are per-fixture, and the scope decision plus the Phase 4 fixture keep them valid (`not affected`). Tool inventory: a new `tools/*.py` needs a `tools/TOOL_DESCRIPTIONS.md` row, which is target row 6 (`tools/check_tool_descriptions_sync.py` docstring line 2). Generated blocks: `N/A: none of the `generate_reference_table.py` domains covers `tools/` (its domain table names `scripts/`, `config/`, and `registry/` sources, checked in Step 3)`.
- Architecture analysis: `tools/` is not in `.importlinter`'s `root_packages` (which lists `agent`, `db`, `mcp_servers`, `rag`, `shared`, `eventbus`, `audit_store`), so `lint-imports` has no contract over these files; `N/A` with that evidence. Both target tools import only the standard library and sibling `tools/_workitem_*` modules (`tools/generate_workitem.py` line 85 imports `tools._atomic_write`; `tools/check_workitem_structure.py` lines 85-106), and no `scripts/` module imports either tool (checked in Step 3).
- Dependency graphing: the concrete change list is the six target rows. No `scripts/` file names `slugify_title`, `issue_output_path`, or the checker as a module; the checker is run as a subprocess by `tools/finalize_procedures.py`, `tools/generate_repeated_procedures.py`, `tools/check_procedure_batch.py`, and `tools/amend_plan.py`, always with `--file <procedure>`: `not affected: the new finding is guarded by `kind == "issue"`` (checked in Step 3). No consumer parses the checker's finding categories (searched `category` in those four callers: no match).
- Historical analysis: 30-day commits per file are in the Affected areas table (`tools/TOOL_DESCRIPTIONS.md` 138, `tests/tools/test_check_workitem_structure.py` 13, `tools/check_workitem_structure.py` 11, `tools/generate_workitem.py` 1, `tests/tools/test_generate_workitem.py` 0). No regression to localize: the Issue describes never-fixed behavior, so `git log -S` is not used. Operational dependency inspection: no port, socket, or database file is involved, and no dependency is upgraded, so `ss`, `fuser`, and `pip-audit` are `N/A` with that reason.
- Validation quality baseline (measured in Step 5 on both tool targets): `radon cc` — highest rank B in each file (`main`, `extract_fenced_skeleton`, `generate_all_rows` in `tools/generate_workitem.py`; `discover_documents`, `main`, `collect_single_file_findings`, `collect_findings` in `tools/check_workitem_structure.py`), no C or worse; `vulture` at 80 confidence — no finding; `bandit` on both files — no issue (only the standard "test in comment" warnings); sizes 28059 and 18183 against the 32768-byte `DEFAULT_LIMIT`, neither baselined. `diff-cover`: `N/A: coverage measures `scripts/` only (`--cov=scripts`, `rules/toolchain.md` section 7) and no `scripts/` file changes`, the same recording as the sibling adrval001 Plan; Phase 7 re-runs the tools size gate and the two test modules instead, and confirms no `scripts/` file entered the diff.
- Release units: the generator fixtures cannot pass before the generator change lands, and the checker fixtures cannot pass before the checker wiring lands, so each pair is one unit (see `### Release units`).

## Implementation steps
1. **Phase 1: Generator fixtures**
   - [ ] Add the punctuated-title, six-word-title, and no-ASCII-word fixtures and confirm all three fail (REQ-001, REQ-002, REQ-006; `tests/tools/test_generate_workitem.py`)
2. **Phase 2: Shared slug rule**
   - [ ] Create the canonical regex, the four-word cap, `normalize_issue_slug`, the three-part filename parser, and the `filename-slug` finding builder (REQ-001, REQ-003, REQ-004; `tools/_workitem_slug_rules.py`)
3. **Phase 3: Generator wiring**
   - [ ] Make `slugify_title` delegate to `normalize_issue_slug` and raise `GenerationError` on an empty slug, measuring `wc -c` before and after (REQ-001, REQ-002, REQ-005; `tools/generate_workitem.py`)
4. **Phase 4: Checker fixtures**
   - [ ] Add the dotted-slug, five-word-slug, archived-counterpart, compliant-name, companion-name, and existing-fixture-name cases and confirm the two bad-name cases fail (REQ-004, REQ-006; `tests/tools/test_check_workitem_structure.py`)
5. **Phase 5: Checker wiring**
   - [ ] Call the finding builder in `collect_single_file_findings` and `collect_findings` under the non-archived `issue` guard, measuring `wc -c` before and after (REQ-004, REQ-005; `tools/check_workitem_structure.py`)
6. **Phase 6: Tool inventory rows**
   - [ ] Add the new module's row and extend the generator and checker rows with the normalization and the `filename-slug` category (REQ-007; `tools/TOOL_DESCRIPTIONS.md`)
7. **Phase 7: Verification**
   - [ ] Run both test modules, the three mutation checks, the live-corpus runs (`check_workitem_structure.py` with and without `--file`, `generate_workitem.py --kind issue --dry-run` on a punctuated title), `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`, and `uv run python tools/run_validation_gates.py --full` (REQ-005, REQ-006, REQ-007; `tools/_workitem_slug_rules.py`, `tools/generate_workitem.py`, `tools/check_workitem_structure.py`). No file under `scripts/` or `config/` changes, so no deploy step is required (`deploy/deploy.sh` copies neither `tools/` nor these tests' behavior into `/opt/llm` for this change).

### Release units
**Unit**: generation-slug | **Phases**: 1, 2, 3 | **Reason**: the Phase 1 fixtures fail until the Phase 2 module and the Phase 3 wiring land, so the three phases cannot be validated alone.
**Unit**: checker-slug-finding | **Phases**: 4, 5 | **Reason**: the Phase 4 fixtures fail until the Phase 5 wiring lands, and Phase 5 also depends on the Phase 2 module.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_generate_workitem.py` | Unit | `uv run pytest tests/tools/test_generate_workitem.py -q` | The three new fixtures fail before Phase 3 and pass after it |
| `tests/tools/test_check_workitem_structure.py` | Unit | `uv run pytest tests/tools/test_check_workitem_structure.py -q` | The two bad-name fixtures fail before Phase 5 and pass after it; every pre-existing fixture keeps its current result |
| `tools/_workitem_slug_rules.py`, `tools/generate_workitem.py`, `tools/check_workitem_structure.py` | Lint, type, security, complexity, size | `uv run ruff format --check` and `uv run ruff check` and `uv run mypy` and `uv run bandit` on each file; `uv run radon cc` and `uv run vulture` on each tool; `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | No finding; radon stays at rank B or better; both files below 32768 bytes; no new size violation and no baseline edit |
| Live corpus | Integration | `uv run python tools/check_workitem_structure.py`; `uv run python tools/check_workitem_structure.py --archived-status`; `uv run python tools/generate_workitem.py --kind issue --id ts002 --title "Fix the 0.05 gap, now!" --dry-run` | Both checker runs exit 0 (AC-4); the dry run prints a compliant slug and writes nothing (AC-1) |
| `tools/TOOL_DESCRIPTIONS.md` | Inventory sync | `uv run python tools/check_tool_descriptions_sync.py` | Exit 0 with the new module row present (AC-7) |
| Whole repository | Regression | `uv run pytest tests/ -q` and `uv run python tools/run_validation_gates.py --full` | Green; no `scripts/` file in the diff, so the `diff-cover` gate has nothing to measure |

## Risks
- **Risk**: the new finding fires on an existing active Issue and turns the `workitem-structure` pre-commit hook red → **Mitigation**: measured in Step 3 that 14 of 14 active slugs match the strict form; AC-4 requires the live-corpus run to exit 0, and any new finding is reported to the owner instead of being silenced.
- **Risk**: the new finding fires on the existing checker fixtures and changes pinned `len(findings)` or exit-code assertions → **Mitigation**: measured in Step 3 that all 26 timestamped fixture names in `tests/tools/test_check_workitem_structure.py` lack an id segment and so are outside the rule; Phase 4 pins that fact with an explicit fixture rather than relying on it staying true.
- **Risk**: truncating to four words makes two different titles collide (for example two Issues whose first four title words match) → **Mitigation**: the existing `check_collision` path plus the `--seq` zero-padded retry (`tools/generate_workitem.py` lines 263-270, `rules/filename-collision.md`) already handles a colliding path, and the full title is preserved in the H1.
- **Risk**: refusing an empty slug breaks filing an Issue from a Japanese title, which the current tool accepts → **Mitigation**: deliberate behavior change (today such a name fails two phases later); the message names `skills/issue-creator/SKILL.md`'s English-slug instruction, and UNK-03 tracks whether a transliteration is ever wanted.
- **Risk**: `tools/generate_workitem.py` grows toward the 32768-byte gate (4709 bytes of headroom) → **Mitigation**: normalization and the finding body live in `tools/_workitem_slug_rules.py`; the generator gains only an import and a delegation, and `wc -c` is recorded before and after in Phase 3 (REQ-005, AC-5).
- **Risk**: the two `tools/TOOL_DESCRIPTIONS.md` row edits collide with concurrent Plans, because that file has 138 commits in 30 days → **Mitigation**: the edits touch only the three named rows; the commit step rebases onto the upstream branch before pushing, and `tools/check_tool_descriptions_sync.py` is the gate that would catch a lost row.
- **Risk**: the generator and the batch tool keep different behaviors (truncate versus refuse) and an author is surprised → **Mitigation**: both are stated in their `tools/TOOL_DESCRIPTIONS.md` rows (REQ-007) and in the Assumptions section here.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the generator fixtures in `tests/tools/test_generate_workitem.py` | Completed | — | 20261211-182210 |  |
| 2 | Create `tools/_workitem_slug_rules.py` | Completed | — | 20261211-182210 |  |
| 3 | Wire `slugify_title` in `tools/generate_workitem.py` | Completed | — | 20261211-182210 |  |
| 4 | Add the checker fixtures in `tests/tools/test_check_workitem_structure.py` | Completed | — | 20261211-183557 |  |
| 5 | Wire the `filename-slug` finding in `tools/check_workitem_structure.py` | Completed | — | 20261211-183557 |  |
| 6 | Update the three rows of `tools/TOOL_DESCRIPTIONS.md` | Completed | — | 20261211-191318 |  |
| 7 | Verification: mutation checks, live corpus, inventory and size gates, validation gates | Completed | — | 20261211-191348 | mutation checks: revert generator wiring -> 4 generator fixtures fail; revert checker wiring -> 2 checker fixtures fail; ISSUE_SLUG_MAX_WORDS=100 -> 3 long-title fixtures fail; all restores re-verified green. Live corpus: check_workitem_structure.py exit 0 (with and without --file); generate_workitem.py --dry-run on punctuated title prints fix-the-0-05, writes nothing. check_tool_descriptions_sync exit 0; size gate Pass (generate 28518 B, checker 18637 B); radon all A; vulture clean |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-173605_01_tests_tools_test_generate_workitem.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-173605_02_tools__workitem_slug_rules.py.md | 2,7 | Procedure | Completed | — | — |
| implementations/20261211-173605_03_tools_generate_workitem.py.md | 3,7 | Procedure | Completed | — | — |
| implementations/20261211-173605_04_tests_tools_test_check_workitem_structure.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261211-173605_05_tools_check_workitem_structure.py.md | 5,7 | Procedure | Completed | — | — |
| implementations/20261211-173605_06_tools_TOOL_DESCRIPTIONS.md.md | 6 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261211-104220_toolslug001_validate-issue-filename-slugs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-171702
- **Evidence revision**: 31522f9d55e63cb15ac01ea956601607fd32b516
- **Related target files**: `tests/tools/test_generate_workitem.py`, `tools/_workitem_slug_rules.py`, `tools/generate_workitem.py`, `tests/tools/test_check_workitem_structure.py`, `tools/check_workitem_structure.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent and Required Changes 1; Background (`slugify_title` lines 171-173); `skills/issue-creator/SKILL.md` lines 123-126 | `tests/tools/test_generate_workitem.py` | 1 | AC-1, AC-2, AC-6 | `tests/tools/test_generate_workitem.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes 1 (`refuse an empty result`); `skills/issue-creator/SKILL.md` lines 125-126 | `tests/tools/test_generate_workitem.py` | 1 | AC-1, AC-2, AC-6 | `tests/tools/test_generate_workitem.py` | Derived from confirmed evidence |
| REQ-006 | Issue Acceptance Criteria 3 and Testing Expectations | `tests/tools/test_generate_workitem.py` | 1 | AC-1, AC-2, AC-6 | `tests/tools/test_generate_workitem.py` | Explicit in issue |
| REQ-001 | Issue Implementation Intent and Required Changes 1; Background (`slugify_title` lines 171-173); `skills/issue-creator/SKILL.md` lines 123-126 | `tools/_workitem_slug_rules.py` | 2, 7 | AC-1, AC-3, AC-4 | `tests/tools/test_generate_workitem.py`, `tests/tools/test_check_workitem_structure.py` | Confirmed by repository evidence |
| REQ-003 | Step 3 evidence: `_PLAN_SLUG_RE` (`tools/generate_workitem.py` line 108) versus `_SLUG_RE` (`tools/generate_issue_batch.py` line 57) | `tools/_workitem_slug_rules.py` | 2, 7 | AC-1, AC-3, AC-4 | `tests/tools/test_generate_workitem.py`, `tests/tools/test_check_workitem_structure.py` | Derived from confirmed evidence |
| REQ-004 | Issue Required Changes 2 and Acceptance Criteria 2; Step 3 corpus measurement (14 active compliant, 1029 of 1972 archived not) | `tools/_workitem_slug_rules.py` | 2, 7 | AC-1, AC-3, AC-4 | `tests/tools/test_generate_workitem.py`, `tests/tools/test_check_workitem_structure.py` | Confirmed by repository evidence |
| REQ-001 | Issue Implementation Intent and Required Changes 1; Background (`slugify_title` lines 171-173); `skills/issue-creator/SKILL.md` lines 123-126 | `tools/generate_workitem.py` | 3, 7 | AC-1, AC-2, AC-5 | `tests/tools/test_generate_workitem.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes 1 (`refuse an empty result`); `skills/issue-creator/SKILL.md` lines 125-126 | `tools/generate_workitem.py` | 3, 7 | AC-1, AC-2, AC-5 | `tests/tools/test_generate_workitem.py` | Derived from confirmed evidence |
| REQ-005 | Issue Constraints 1 (28059 bytes against the 32768-byte gate); `tools/check_module_size.py` line 43 | `tools/generate_workitem.py` | 3, 7 | AC-1, AC-2, AC-5 | `tests/tools/test_generate_workitem.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes 2 and Acceptance Criteria 2; Step 3 corpus measurement (14 active compliant, 1029 of 1972 archived not) | `tests/tools/test_check_workitem_structure.py` | 4 | AC-3, AC-4, AC-6 | `tests/tools/test_check_workitem_structure.py` | Confirmed by repository evidence |
| REQ-006 | Issue Acceptance Criteria 3 and Testing Expectations | `tests/tools/test_check_workitem_structure.py` | 4 | AC-3, AC-4, AC-6 | `tests/tools/test_check_workitem_structure.py` | Explicit in issue |
| REQ-004 | Issue Required Changes 2 and Acceptance Criteria 2; Step 3 corpus measurement (14 active compliant, 1029 of 1972 archived not) | `tools/check_workitem_structure.py` | 5, 7 | AC-3, AC-4, AC-5 | `tests/tools/test_check_workitem_structure.py` | Confirmed by repository evidence |
| REQ-005 | Issue Constraints 1 (28059 bytes against the 32768-byte gate); `tools/check_module_size.py` line 43 | `tools/check_workitem_structure.py` | 5, 7 | AC-3, AC-4, AC-5 | `tests/tools/test_check_workitem_structure.py` | Confirmed by repository evidence |
| REQ-007 | Step 3 evidence: `tools/TOOL_DESCRIPTIONS.md` rows 174 and 302 name the categories and the naming convention; `tools/check_tool_descriptions_sync.py` docstring | `tools/TOOL_DESCRIPTIONS.md` | 6 | AC-7 | `uv run python tools/check_tool_descriptions_sync.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-173605 -->
