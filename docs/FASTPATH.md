# Fast path design (task 612, built by tasks 630 to 633)

**Goal:** when a fault repeats, show the proven earlier fix quickly. It is a suggestion beside the normal search, never a
replacement for checking it.

## Order
1. **Tier 1, exact:** same model and same fault code. Ranked by: seen on this asset before, symptom match, confidence,
   occurrences. The best case plus up to 2 alternatives, each with its success rate.
2. **Tier 2, vector:** only if tier 1 finds nothing. Cosine search over the published chunks of resolved cases, at or
   above `learning.fastpath_gate_threshold`.
3. **Miss:** use the normal hybrid search.

## Gate (both tiers)
The case is `active`, not stale, not under caution, and has no more failures than successes. A case for another fault
code is never returned. Customers and anonymous callers get nothing. `flags.fastpath_enabled` is off by default.

## Staleness (632)
A case remembers the version of each document recommended on its ticket. `mark_stale` compares them with
`kb.documents`; a changed, switched-off or removed document marks the case stale and takes it out of search.
Re-validation is done by the automatic gates (700) and the nightly run (671).

## Shadow mode (633)
For a fast-path hit, the normal search also runs (in a background thread). "Agrees" means the case, or a document it
was learned from, is in the first 4 results. `shadow_report` gives runs, disagreement rate and times per tier. This
compares what was found, not the wording of an answer.

## Code
`app/modules/retrieval/fastpath/service.py`: `lookup`, `tier1`, `tier2`, `mark_stale`, `shadow`,
`shadow_in_background`, `shadow_report`.
