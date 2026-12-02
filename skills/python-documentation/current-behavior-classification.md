# Current behavior classification

Moved from `rules/coding.md` ("Documentation notes — Current behavior classification"). Used by
`python-documentation` and by the `python-refactoring` discovery step.

When a `docs/*.md` note describes a gap between what a reader might expect
and what the code actually does, classify it into exactly one of these five
categories before writing it (do not use unlabeled "Current behavior" /
"現在の動作" framing as a catch-all):

| Classification | Action |
|---|---|
| Accepted current specification | The described behavior is correct and intentional. Write it as plain prose in the normal section — no special heading/framing, no "Current behavior" label. |
| Implementation fix required | The code has a real bug. File a Markdown issue under `issues/` (see existing files for the format), cross-reference it from the doc, and do not silently patch the doc to match the bug. |
| Documentation fix required | The doc itself is wrong (stale example, wrong command name, wrong file reference). Fix the doc directly; remove the note once the surrounding text is accurate. |
| Issue already tracked | The discrepancy is already filed. Cross-reference the existing entry; remove the redundant inline note. |
| Obsolete and removable | The discrepancy no longer exists (verify against current code first). Delete the note. |

Ambiguous cases default to "Implementation fix required" (file an issue) —
an unnecessary issue is cheaper to undo than silently accepting a real
discrepancy. Never delete a note without first verifying against current
code that the discrepancy it describes no longer applies.
