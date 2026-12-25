# rules/coding-conditional.md — Conditional Coding Rules

Moved from `rules/coding.md`; load it when writing a Plan that defers a sub-task behind sign-off,
when deprecating or removing a symbol, when Bandit reports a finding, or when reviewing a small
module as a merge candidate in `scripts/agent/` or `scripts/mcp_servers/`.

## Deprecation policy

Deprecated symbols are removed the next time `plans/` touches the corresponding file for an
unrelated reason, provided a zero-caller `rg` re-check still holds. This applies to all
future deprecations unless a different interval is explicitly documented in the deprecation
comment itself.

## Explicit sign-off gates

When a requirement splits work into independently schedulable sub-tasks and gates a later
sub-task behind "explicit sign-off before implementation," document the required sign-off
channel in the follow-up issue/plan entry. The preferred channel is a comment on the
corresponding `plans/` entry (most discoverable for implementers). Alternative channels:
comment on the original issue, or a short-lived approval note in `issues/` referencing both
the issue and the plan. The record must be a maintainer statement that the risk assessment
for the gated sub-task is acceptable.

## Bandit priority findings

Must resolve before merge:

| Code | Issue | Fix |
|---|---|---|
| B105/B106 | Hardcoded password/token | Move to env/conf.d |
| B301/B302 | Pickle deserialization | Replace with JSON or Pydantic |
| B501/B502 | TLS verification disabled | Never in production |
| B608 | SQL injection in f-string query | Parameterized queries |
| B404 | subprocess import | Acceptable; document why |
| B603 | subprocess without shell=True | Preferred; document if shell=True needed |

If a finding is a false positive, suppress with an inline justification (see Suppression
governance above):

```python
result = subprocess.run(cmd)  # nosec B603 — cmd is a validated static list, no user input
```

## Small-file merge policy

Applies to `scripts/agent/` and `scripts/mcp_servers/`. Moved from the former ADR-019; it is a development
rule, not an architecture decision, and its approval history is in Git history.

- **Candidate**: a leaf module of 2 KB or less with exactly one production importer is a merge candidate;
  the importer is the target module. Count importers as AST-based production imports inside `scripts/`
  (`uv run python tools/scan_import_graph.py`), not by text grep. No inventory of candidates is kept in
  any document; read the graph when a candidate is reviewed.
- **Zero importers**: a leaf module with no production importer is a dead-code review case, not a merge
  case, because a merge needs an importer as its target. A module launched by `python -m <module>` (deploy
  scripts, operations docs) is an entry-point use even without `__main__.py` naming, which the graph cannot
  see.
- **Two or more importers**: not a candidate; a merge would change the public surface of several consumers
  and needs a separate decision.
- **Exempt**: recorded Path C splits (for example `scripts/agent/tool_call_identity.py`, whose path is cited
  by ADR-003), every `__init__.py`, and entry points (`scripts/agent/__main__.py`,
  `scripts/mcp_servers/mdq/__main__.py`, and the `scripts/mcp_servers/server.py` run module registered as
  `__main__`). No merge of an exempt file is approved by this rule.
- **Before merging**: obtain per-candidate owner approval (the rule does not approve any merge); run
  `uv run lint-imports` (all contracts kept) before and after; update every doc that cites the moved path.
- **Merging a tool-catalog module**: re-target `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`,
  which imports tool modules across package boundaries.
- **Deleting a flagged module**: update a test that cites it first.
