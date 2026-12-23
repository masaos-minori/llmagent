# rules/coding-conditional.md — Conditional Coding Rules

Moved from `rules/coding.md`; load it when writing a Plan that defers a sub-task behind sign-off,
when deprecating or removing a symbol, or when Bandit reports a finding.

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
