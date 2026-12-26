---
name: batch-review
description: |
  Use this skill to run the repeated review-to-implementation instruction over a target list:
  review, issue filing, planning, procedure generation, implementation, and publication, one
  batch at a time, with a report after each batch and a stated stop rule.
  Do NOT use it for a single fix or a single pipeline stage; use that stage's skill.
---

# Batch Review Skill

## Purpose

Order the existing pipeline skills over a target list. This skill owns batching, progress, and
stopping only; every stage follows its own skill, and no step of those skills is restated here.

## When to use

- The user gives a list of targets (areas, files, Issues, or Plans), often in a `memo*.md` file,
  and asks to carry them through the pipeline.

## Rules

- Run the stages and the targets one at a time. No parallel execution.
- Report after each batch and record it in the progress file before starting the next.
- Stop after a round that files no High priority Issue.
- A live instruction of the user overrides the stage list and the stop rule.

Procedure: `workflow.md`.
