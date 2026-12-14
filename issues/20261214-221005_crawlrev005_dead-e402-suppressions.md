# Sixteen noqa comments in the crawler modules suppress a rule that is already off, for a cycle that does not exist

## Priority
Medium

## Summary
Every `# noqa: E402` comment in `scripts/rag/ingestion` - 16 of them across five modules - carries
the justification "local import for circular dependency avoidance", and each half of that
justification is false: the imports are module-level, not local, and `tools/scan_import_graph.py`
reports no cycle touching those modules. E402 is also globally ignored in `pyproject.toml:39-40`, so
all 16 comments are inert - `ruff check --select RUF100 scripts/rag/ingestion` reports exactly 16
`unused-noqa` findings. Delete the dead suppressions and the false rationale, and either move the
imports to the top block or state the real reason for their placement.

## Background
The suppressions, all in `scripts/rag/ingestion`, all with identical wording:

| File | Lines carrying `# noqa: E402` | Count |
|---|---|---|
| `orchestrator.py` | `:25`, `:28`, `:31`, `:34-37`, `:40`, `:43`, `:45` | 10 |
| `crawl_persister.py` | `:24`, `:25` | 2 |
| `language_resolver.py` | `:15`, `:18` | 2 |
| `content_extractor.py` | `:21` | 1 |
| `link_discovery.py` | `:23` | 1 |

They are the whole of the package's suppression inventory: `rg -c "noqa" scripts/rag/ingestion` sums
to 16, and every one of them is E402 (the repository total is 166). `ruff check --select RUF100
scripts/rag/ingestion --statistics` reports `16 unused-noqa`, all fixable - meaning none of them
suppresses anything that would currently fire.

The rule they suppress is switched off repository-wide in `pyproject.toml:39-40`:

```
# E402 intentionally excluded: local imports used for circular dependency avoidance
ignore = ["E501", "E402"]
```

`ignore` already covers the case, so the inline comments are redundant by construction. Both were
introduced together in one commit (`f85ca756a`, "feat: add implementation procedures and rag
ingestion modules").

The circular-dependency claim is testable and false. Measured with
`uv run python tools/scan_import_graph.py scripts/rag/ingestion/orchestrator.py
scripts/rag/ingestion/content_extractor.py scripts/rag/ingestion/crawl_persister.py
scripts/rag/ingestion/link_discovery.py scripts/rag/ingestion/language_resolver.py`:

```
rag.ingestion.orchestrator: fan-in 1 fan-out 8 -> ['db.helper', 'rag.ingestion.content_extractor', ...]
rag.ingestion.content_extractor: fan-in 2 fan-out 1 -> ['rag.ingestion.crawler_utils']
rag.ingestion.crawl_persister: fan-in 2 fan-out 2 -> ['rag.ingestion.crawler_utils', 'rag.ingestion.pipeline_utils']
rag.ingestion.link_discovery: fan-in 2 fan-out 2 -> ['rag.ingestion.crawler_utils', 'rag.ingestion.robots']
rag.ingestion.language_resolver: fan-in 2 fan-out 2 -> ['rag.ingestion.crawler_utils', 'rag.utils']
cycles touching the named modules: none
```

No module in `rag.ingestion` imports `orchestrator`, `content_extractor`, `crawl_persister`,
`link_discovery`, or `language_resolver` (`orchestrator.py`'s fan-in of 1 is `crawler.py`), and
`crawler_utils.py` imports only `rag.utils` (`:24`), which imports `shared.vector_validation` and
`rag.models_result` - neither of which reaches `rag.ingestion`.

Two same-package counter-examples show the pattern is not required: `http_fetcher.py:19` imports
`rag.ingestion.crawler_utils` at the top with no suppression, and `robots.py:31` does the same, while
`content_extractor.py:20`, `crawl_persister.py:23`, `language_resolver.py:14`, and
`link_discovery.py:23` carry the "avoid circular imports" comment (`orchestrator.py:22`,
`content_extractor.py:19`) for the identical import edge.

What the placement actually is: module-level imports written after `logger =
logging.getLogger(__name__)` (for example `orchestrator.py:20` then `:22-45`), which ruff would flag
as E402 if the rule were not ignored. `uv run ruff check --select E402 --output-format concise scripts
tests` reports 38 violations repo-wide, 8 of them in these modules (`content_extractor.py:20`,
`crawl_persister.py:23`, `language_resolver.py:14,17`, `orchestrator.py:24,27,30,33,39,42`). The
remaining 30 sit in `scripts/eventbus/` (5), `scripts/agent/` (4, `cmd_config.py:21-25`), and test
files (21, mostly `tests/db/test_db_recovery.py`).

A related dead block: `content_extractor.py:12-15` reads

```
from typing import TYPE_CHECKING
...
if TYPE_CHECKING:
    pass
```

an empty type-checking block - the residue of the same edit, importing a name nothing uses.

## Problem
- 16 comments assert a dependency structure that the import graph disproves, and the file that
  records the policy globally (`pyproject.toml:39`) repeats the same false reason. A reviewer who
  trusts either will not move the imports, so a wrong architecture claim keeps propagating through
  the package.
- The suppressions are invisible debt: `RUF100` is deferred in `pyproject.toml:46-49` ("224 findings
  measured ... Re-evaluate as its own dedicated requirement"), so nothing currently reports these 16
  as unused, and each new crawler module written in this style adds another.
- The real reason the imports sit below `logger = ...` is unstated. There is one: none. The
  placement is what the ignore list hides, and the inline comments claim a reason the code does not
  have.
- Function-level imports elsewhere in the same package (`orchestrator.py:119`
  `from db.helper import SQLiteHelper`) are the *actual* deferred-import sites, and they are governed
  by the PLC0415 deferral (`pyproject.toml:42-44`), not by E402. Conflating the two makes the
  suppression policy unreadable: the package has both styles and attributes both to one rule.
- `content_extractor.py`'s empty `if TYPE_CHECKING: pass` block imports `TYPE_CHECKING` for nothing
  and will confuse any later attempt to type-hint that module.

## Reason for Change
- The suppression-governance rule is already written down: `rules/coding.md:42` requires every
  `# noqa` to carry an inline justification, and `rules/tool-gates.md:42` /
  `docs/00_governance/governance_04_documentation-checks.md:170` gate on that format. These 16 pass
  the gate while their justification is false, which is the failure mode the gate cannot see - a
  well-formed comment asserting something the code disproves.
- `issues/20261214-215055_ingestrev011_module-docstring-class-miscount.md` and
  `issues/20261214-204014_piprev014_stale-docstring-claims.md` filed the same class of finding
  (a claim the code does not support) for docstrings; this is the same class attached to a lint
  suppression, where it also misstates a repository-wide policy in `pyproject.toml`.
- `issues/20261214-221011_crawlrev011_merge-crawler-wrapper-modules.md` proposes merging
  `content_extractor.py` and `language_resolver.py`; merging two modules that each carry a false
  import-placement claim bakes the claim into the merged file, so the placement cleanup should be
  decided before or with that merge.

## Implementation Intent
- Option A (recommended) - make the code match the ordinary contract: move each
  `rag.ingestion.*` / `rag.utils` module-level import into the normal top import block in
  `orchestrator.py`, `content_extractor.py`, `crawl_persister.py`, `language_resolver.py`, and
  `link_discovery.py`, following the import-layer order the package already uses (stdlib, third-party,
  first-party), delete all 16 `# noqa: E402` comments, delete the "Import here to avoid circular
  imports" comments (`orchestrator.py:22`, `content_extractor.py:19`), and delete the empty
  `if TYPE_CHECKING: pass` block in `content_extractor.py:14-15` (and its now-unused
  `from typing import TYPE_CHECKING` import). Keep the `TYPE_CHECKING` blocks that hold real
  type-only imports (`orchestrator.py:18-19`, `http_fetcher.py:25-28`, `crawl_persister.py:17-18`,
  `link_discovery.py:15-16`).
- Option B - keep the placement and fix the record: delete the 16 dead `# noqa: E402` comments, keep
  `E402` in `pyproject.toml`'s `ignore`, and rewrite the comment at `pyproject.toml:39` so it states
  the actual reason the rule is off (import-placement style across the repository, 38 violations
  measured 2026-12-14) instead of a circular-dependency claim.
- Under either option, reword `pyproject.toml:39` - the current wording is the repository-level
  version of the same false claim, and it is where the next reviewer will look.
- Do not enable `E402` in this change: enabling it would fire on 30 sites outside the crawler
  allocation (`scripts/eventbus/`, `scripts/agent/commands/cmd_config.py`, 21 test sites), which is
  a separate, cross-allocation decision to be filed once its blast radius is agreed.

## Target Files or Areas
- `scripts/rag/ingestion/orchestrator.py` (`:18-45`)
- `scripts/rag/ingestion/content_extractor.py` (`:10-22`)
- `scripts/rag/ingestion/crawl_persister.py` (`:13-26`)
- `scripts/rag/ingestion/language_resolver.py` (`:9-19`)
- `scripts/rag/ingestion/link_discovery.py` (`:10-26`)
- `pyproject.toml` (`:37-44`, the comment above `ignore` only under Option B; `ignore` itself unchanged)

## Required Changes
- `rg -c "noqa" scripts/rag/ingestion` returns zero.
- `rg -n "avoid circular" scripts/rag/ingestion` returns zero, and `pyproject.toml` no longer claims
  E402 is off for circular-dependency reasons.
- `uv run ruff check --select RUF100 scripts/rag/ingestion` reports no findings, shrinking the
  deferred unused-noqa backlog recorded at `pyproject.toml:46-49` by 16.
- `content_extractor.py` contains no empty `if TYPE_CHECKING:` block and no unused `TYPE_CHECKING`
  import.
- Under Option A: `uv run ruff check --select E402 scripts/rag/ingestion` reports zero findings,
  proving the five modules no longer rely on the ignore entry.

## Constraints
- Behavior-preserving: import order within the package must not change any observable behavior. The
  measured graph is acyclic (`cycles touching the named modules: none`), so the moves cannot create
  a runtime partial-initialization failure.
- The import-layer contract stays intact: `rag` may import `db` and `shared` and must not import
  `agent` or `mcp_servers` (`.importlinter` contracts `rag-no-agent-or-mcp_servers`, and the header
  comment in `.importlinter`). These contracts are package-level, so intra-package reordering does
  not affect them; `uv run lint-imports` must still report 10 kept contracts.
- Do not change `pyproject.toml`'s `ignore` list values, `select` list, or the PLC0415 and RUF100
  deferrals - those are recorded decisions with measured counts
  (`plans/done/20260806-133908_plan.md`, `plans/done/20260806-134805_plan.md`). Only the wording of
  the `E402` comment is in scope, and only under Option B.
- Do not touch the 4 E402 suppressions in `scripts/agent/commands/cmd_config.py:21-25` or the 21 in
  test files: they belong to other allocations.
- Do not convert the deferred `from db.helper import SQLiteHelper` at `orchestrator.py:119` into a
  top-level import in this change; that move belongs with the session-connection question in
  `issues/20261214-221006_crawlrev006_conditional-header-dead-fallback.md`.

## Acceptance Criteria
- `rg -c "noqa" scripts/rag/ingestion` is empty and `uv run python tools/check_suppression_justification.py`
  is green (it has fewer items to check, not different ones).
- `uv run ruff check scripts tests` is green with the unchanged `pyproject.toml` configuration.
- `uv run mypy scripts` stays green at 516 files (2026-12-14 baseline) - the `TYPE_CHECKING` blocks
  that were kept still resolve their annotations.
- `uv run lint-imports` reports the same 10 kept contracts.
- `uv run pytest tests/rag/ingestion -q` is green, and `uv run pytest tests/rag -q` matches the 1050
  passed baseline.

## Testing Expectations
- No new tests are required: the change is a suppression and import-placement cleanup. Run
  `uv run pytest tests/rag/ingestion -q` after each module edit, so an accidental behavior change
  (for example deleting a `TYPE_CHECKING` block that a real annotation needs) shows up immediately
  as a mypy error or a `NameError` at import time.
- Prove the acyclic claim inside the change: re-run
  `uv run python tools/scan_import_graph.py` on the same five modules after the move and record that
  "cycles touching the named modules: none" is unchanged - that line is the answer to anyone who
  later argues the placement was load-bearing.
- If Option A is taken, run `uv run ruff check --select E402,I scripts/rag/ingestion` to confirm both
  the placement and isort ordering are clean without the ignore entry doing the work.

## Documentation Impact
- `pyproject.toml:39` comment wording (Option B). No `docs/` page documents E402 today
  (`rg -n "noqa" rules/*.md` shows only the general justification rule at `rules/coding.md:42`), so
  no documentation page needs an edit; if the repository later adopts a policy for deferred imports
  (PLC0415 vs E402), that belongs in `rules/coding.md`, not here.
- No test documentation change.

## Out of Scope
- Enabling `E402` repository-wide, and the 30 violations that would then fire in `scripts/eventbus/`,
  `scripts/agent/commands/cmd_config.py`, and `tests/` - a separate cross-allocation decision.
- The RUF100 (`unused-noqa`) backlog beyond these 16 (`pyproject.toml:46-49`) and the PLC0415
  backlog (`pyproject.toml:42-44`).
- Function-level imports in `crawl_persister.py` and `orchestrator.py` as code-shape decisions -
  `issues/20261214-221007_crawlrev007_crawl-persister-write-duplication.md` and
  `issues/20261214-221006_crawlrev006_conditional-header-dead-fallback.md`.
- Merging `content_extractor.py` and `language_resolver.py` - `issues/20261214-221011_crawlrev011_merge-crawler-wrapper-modules.md`.

## Dependencies
- Should land before, or together with,
  `issues/20261214-221011_crawlrev011_merge-crawler-wrapper-modules.md`, which merges two of the five
  files and should not carry the false placement rationale into a new module.
- Independent of `issues/20261214-221001_crawlrev001_cross-host-hop-policy.md` through
  `issues/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md`; no behavioral
  overlap.
- No dependency on `scripts/db/`, `scripts/shared/`, `scripts/mcp_servers/`, or config files.

## Unresolved Questions
- 不明: is the placement of these imports below `logger = logging.getLogger(__name__)` an intentional
  house style (logger first, imports after) or an artifact of generated code? The same commit
  introduced the global ignore and the inline comments
  (`f85ca756a`), and no document states a preference. Option A assumes there is no intentional
  reason; if there is, Option B is correct instead.
- 不明: should the repository ever re-enable `E402`? The measured 38 sites (8 here) suggest a modest
  cost after this cleanup for `scripts/` production code (9 remaining: 5 in `scripts/eventbus/`, 4 in
  `scripts/agent/commands/cmd_config.py`), but the 21 test-file sites are mostly deliberate
  (mid-file imports after fixtures in `tests/db/test_db_recovery.py`). No document decides the
  scripts-vs-tests split.
- 不明: does the deferred `from db.helper import SQLiteHelper` inside `orchestrator.py:119` exist to
  keep `rag.ingestion` importable without `db` present at import time, or is it leftover? The
  `.importlinter` contract allows `rag -> db`, so a top-level import is permitted; the answer changes
  `issues/20261214-221006_crawlrev006_conditional-header-dead-fallback.md`'s options.
- 不明: should this cleanup be a repo-wide sweep of unused suppressions instead, given 166 `noqa`
  comments exist and RUF100 is deferred? That decision belongs to whoever owns the RUF100
  re-evaluation noted in `pyproject.toml:46-49`.

## AI Implementation Instruction
Take one module at a time, in the order `content_extractor.py`, `language_resolver.py`,
`crawl_persister.py`, `link_discovery.py`, `orchestrator.py` (smallest fan-out first). For each: move
the import block to the top, delete its `# noqa: E402` comments and the "avoid circular imports"
comment, then run `uv run ruff check scripts/rag/ingestion` and `uv run pytest tests/rag/ingestion -q`
before starting the next module. Never batch the five moves: if a move is wrong, the failing test names
the module. Finish with `uv run mypy scripts`, `uv run lint-imports`, and a re-run of
`uv run python tools/scan_import_graph.py` on the five modules, and put the graph line
("cycles touching the named modules: none") in the commit message as the evidence the false rationale
was removed rather than hidden.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion crawler review) -> `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-221005
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/content_extractor.py`, `scripts/rag/ingestion/crawl_persister.py`, `scripts/rag/ingestion/language_resolver.py`, `scripts/rag/ingestion/link_discovery.py`, `pyproject.toml`
