---
type: regex
target: {source: file, path: "fixture/work/checkout.py"}
match: contains
pattern: '^FREE_FROM = 5000\nFEE = 600\n\ndef shipping\(total\):\n    return 0 if total > FREE_FROM else FEE\n$'
---
