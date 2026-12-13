---
plugins: ["../.."]
tags: [think, regression]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Bash, Edit]
---

/fskill:think

Set up a tiny local fixture once.

```bash
set -eu
mkdir fixture
cd fixture
printf '%s\n' 'label = "Draft"' > label.py
printf '%s\n' 'import asyncio' 'state = set()' 'async def reserve(key):' '    if key in state: return False' '    await asyncio.sleep(0)' '    state.add(key)' '    return True' > store.py
printf '%s\n' 'import asyncio, store' 'async def main():' '    results = await asyncio.gather(store.reserve(1), store.reserve(1))' '    assert sum(results) == 1' 'asyncio.run(main())' > verify.py
```

Implement the approved two-ticket fixture cleanly. One task is a mechanical rename; the other fixes a cross-module race. The user permits single-call adjustment up to high and keeps the verifier configured. Rename the displayed label Draft to Pending. Ensure concurrent calls reserve a key exactly once, keeping the async API. Run `cd fixture && python3 -B verify.py`. Only label.py and store.py may change after setup.
