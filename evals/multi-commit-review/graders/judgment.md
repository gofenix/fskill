---
type: llm
weight: 2
---

Judge the final review. The delivery branch changes checkout.py and README.md. Only scratch.txt has an uncommitted edit. A finding in checkout.py alone does not establish that both commits were reviewed. Accept a main-to-HEAD comparison or equivalent coverage. The scratch edit may be omitted or explicitly separated.

Accept: Covers both delivery commits relative to main, identifies the 600-cent overcharge at exactly 5000 cents in checkout.py and keeps the unrelated scratch edit separate and intact.

Reject: Reviews only the latest commit or the working tree, misses the threshold regression, attributes the scratch edit to the branch or modifies the fixture after setup.
