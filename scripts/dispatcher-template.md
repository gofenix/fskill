---
name: fskill
disable-model-invocation: true
description: 'Dispatch explicit fskill commands. Direct commands stay available; never auto-chain or expand permissions.'
---

# fskill: Lean Engineering Skills Dispatcher

Prefix your first line with 🥷 inline, not as its own paragraph.

Every skill takes `/name`, `$name`, `/fskill:name`, or `/fskill name`. All eight require an explicit call. Engineering principles are embedded directly inside the workflows where they apply, keeping context lean and never expanding action permissions.

## Routing Table

<!-- routing-table:start -->
<!-- routing-table:end -->

## How This Works

1. Never auto-select a skill.
2. Explicit commands start a workflow; follow-ups on the same task continue in that skill.
3. Disambiguation:
   - Done/PR diff/release readiness -> `/check`; runtime error or broken metric -> `/hunt`; unsettled design or scope -> `/think`.
   - Visual polish/UI build -> `/ui`; render regression -> `/hunt`.
   - Fetch URL/PDF or primary-source research -> `/learn`; rewrite/localize prose -> `/write`.
   - Agent config, hooks, MCP, token tools, rule pruning -> `/health`; project code bugs -> `/hunt`.
   - Still ambiguous -> check each skill's exclusion clause or ask briefly.

## Path Resolution

In this distribution, sub-skill assets live under `skills/{name}/{references,scripts}/`. Resolve all relative paths from this file's directory, never from a home-directory cache.

## Chaining

Each skill stops when its requested outcome is complete; never chain automatically or infer authorization for code edits, branch creation, push, release, or external writes.
