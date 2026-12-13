# Retrieval and RAG design (task 522)

**Owner:** M1. **To review:** M3 (graphs, prompts), M4 (citation chips), M2 (database, deploy). One part per step below.

## 1. Index (owner M1; written by ingestion)
- **In:** documents (manual, SOP, bulletin) and gate-passed cases.
- **Out:** `kb.documents` rows and `kb.chunks` rows: `doc:section:chunk` id, text, 1536-number vector, full-text column,
  `acl_role`, `product_id` (contract C2).
- **Choice:** PostgreSQL with pgvector (D-019). Rejected: Azure AI Search (second store, second access model, cost).
- **Fails:** a wrong vector size is refused by the embedder and by the table; re-running the same ids changes nothing.

## 2. Query rewrite (owner M1)
- **In:** the question and up to 6 earlier turns. **Out:** one short search query.
- **Fails:** any error or empty reply keeps the original question. Words with digits that the rewrite drops are added back.

## 3. Hybrid search (owner M1)
- **In:** query text and vector, the caller's role, optional product and document types.
- **How:** ONE SQL statement gives a keyword list (`ts_rank`, words joined with OR) and a vector list (cosine), 50 each.
  Both apply the access rule (active document, role); row-level security repeats it. Merged by reciprocal rank fusion,
  `score = sum of 1 / (60 + rank)`; top `retrieval.top_k` (8).
- **Choice:** fusion by rank, because the two scores have different scales. Rejected: adding weighted raw scores (needs
  tuning data we do not have).
- **Fails:** no hits gives an empty list. `retrieval.min_score` can drop weak vector-only matches (0 until measured).

## 4. From 8 to 4 (owner M1)
- **In:** the 8 hits. **Out:** at most 4 that hold the answer, or "not enough".
- **How:** a model judge. **Choice:** the judge, not a score threshold: a rank score says nothing about relevance.
- **Fails:** an unclear reply counts as "not enough".

## 5. Cited answer (owner M1)
- **In:** the question and up to 4 numbered sources. **Out:** text where every line ends with `[S#]`, plus citations
  (chunk id, document, section, quote).
- **Checks in code:** the source exists; every number and code on a line is in a cited source or the question; canary
  tokens (D-077). One retry, then "No reliable source".
- **Limit:** the checks do not prove that a sentence means what the source means. The 40-question set measures that.
- **Fails:** model or search down gives "unavailable". Never a guess.

## 6. Confidence (owner M1)
There is **no confidence number for a retrieved section**: a rank score is not a probability. Confidence exists only for
resolved cases: `(successes + 1) / (tries + 2)`, times 0.8 under caution (D-082). The Copilot shows sources, not a percentage.

## 7. Shortcuts and records
Fast path: `docs/FASTPATH.md`. Every search is logged in `app.retrieval_logs` (query, tier, hits, time).
