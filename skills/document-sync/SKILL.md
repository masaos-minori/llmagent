---
name: document-sync
description: |
  Use this skill to synchronize one or more named, existing `docs/*.md` design
  documents with the current implementation and to add implementation intent.
  Do NOT use it for repository-wide documentation restructuring or for writing a
  new document.
---

# Document Sync Skill

## Purpose

Reconcile named design documents with code while keeping approved design intent.

## Loading order

Read `workflow.md` in this directory and follow it; its Step 0 is the load list.
`governance-review.md` is loaded only when Step 3b applies.

## Core rules

- Single-document rules (evidence, minimal diff, checkers) belong to `skills/python-documentation/`.
- Do not modify source code.
