# Revision Review Mode

Loaded from `write` when the input is a before/after pair of the same text (an uncommitted diff, two drafts, a polish pass from another model or editor) and the question is whether the new version is better.

Done when every changed hunk has a verdict (keep, revert, or blend), each revert or blend names what the new wording lost, and the surfaces that repeat the edited text agree with it. Read the word-level diff (`git diff --word-diff`) against the whole article, not the hunks in isolation: most losses only show against the surrounding paragraphs.

What a polish pass tends to lose, and what to check before keeping a hunk:

- **Voice drift.** Compare the opening and cadence with a passage the author endorsed. A concrete question can turn into a string of abstract labels, a raw reaction into a neutral summary. Restore the author's words where the voice changed and keep useful cuts.
- **A motif chain broken at one link.** A heading, a mid-section line and the closing paragraph often call back to the same image. Neutralizing one occurrence orphans the others. Treat the chain as one unit: keep it all or change it all.
- **Reasoning cut to a bare claim.** A trade-off clause, a "because", or a closing stance gets trimmed for length, leaving a definition the reader could have written. Shorter is not better when the cut part was the point of the paragraph.
- **A concrete number or name blurred.** "All 850 are free to read" becomes "click into any app to read it". Restore the specific.
- **A different assignment.** A target design becomes a rollout plan, or an example from another system becomes a required component. Compare headings, diagrams and conclusions with the brief. Quote the change in scope and restore the original question.
- **A decision the author never made.** Check new framing words against the thesis and trace commitments and conclusions to the source. If “could” became “will” or a proposal became a shipped feature, restore the original certainty and timing. Flag an unsupported design choice without ruling on its technical merits.
- **Forced pairing or hollow restatement.** Distinct or causal points collapsed into a flat "X 与 Y / X 和 Y" title or label (or a mechanical "与 → 及" swap that drops half the substance), or a core section trimmed into generic restatement of earlier sections without new information. Restore the actual relationship or split the points.
- **Doubled phrasing introduced by the edit.** The same noun twice in one sentence, or a closing call-to-action that repeats the ask in the previous paragraph.

Accept the edits that are better: typo and grammar fixes, a truer opening motivation, a run-on that genuinely misread. Judge each hunk on its merits rather than defending either version; reverting every hunk is valid when each edit loses meaning or makes the prose worse.

Titles get a lighter touch. When the author has just chosen a title, flag it only if it misreads or misleads. Any alternative you offer must read more smoothly aloud than the original; an alternative that is merely more literal or more correct gets rejected, and rightly so.

Sync surfaces after the verdicts:

- **Mirrors.** An edit applied to one language only (a figure changed in English, a list extended in Chinese) is drift. Carry each kept change to the other version or revert it on both.
- **Title echoes.** When title words change, find every place that repeats them: cover or social-card image text, image alt text, the mirror's title, summary fields, and cross-links from other posts. An image whose text no longer matches the title needs a new asset, not just new alt text.

Output follows the request. "Is it better?" gets per-hunk verdicts ranked by impact, read-only. "Fix it" gets the edits plus a list of every restored or rewritten sentence the author can veto.
