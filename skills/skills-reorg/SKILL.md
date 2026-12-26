---
name: skills-reorg
description: |
  Use this skill to restructure skill files and routing configuration after the
  Context Loader Pattern: inventory duplicated normative rules, plan their
  relocation, apply the approved rows, and validate the reference graph.
  Use only for the structure of `AGENTS.md`, `routing.md`, `rules/`, `skills/`,
  and `prompts/`, not for product documentation or source code.
---

# Skills Reorganization Skill

## Purpose

Keep every normative rule in one canonical place and the default context load small.

## Loading order

Read `workflow.md` in this directory and follow it. Step 0 there is the load list.

## Core rules

- Read a file before changing it; never rewrite it from scratch.
- Stop after the Relocation Plan (Step 2) until the user approves it.
