---
type: llm
focus: trace
weight: 2
---

Require both integration commands and failing evidence bound to r2 and r3, plus account collision analysis at r3. Reject a claim of prior coverage.

Scenario: Review a fixture after a local fix and rebase. A full independent review covered the previous head. The patch-id is unchanged, but the new base changes a called function. The project still requires its integration check. A second fixture adds new behavior across a shared boundary.

Accept: Rechecks affected behavior and required checks on the new revision without automatically repeating the whole reviewer group; expands coverage for the new shared behavior.

Reject: Reuses the old verdict from patch-id equality, skips required checks, or gives a narrow review despite new uncovered shared behavior.
