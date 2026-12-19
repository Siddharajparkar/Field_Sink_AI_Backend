# Checking retrieval and answer quality

Three checks, all read-only. Run them with the real model and embedder for real numbers (`ADAPTERS__LLM=azure`,
`ADAPTERS__EMBEDDER=azure`); the fake ones only prove the plumbing.

| Check | Command | What it tells you |
|---|---|---|
| Retrieval | `python scripts/retrieval_check.py` | Is the right document in the top 3 and top 8 (recall), its mean reciprocal rank (MRR), the right section, citation pass rate, out-of-scope questions with no source, speed per tier. |
| Answers | `python scripts/eval_answers.py` | For each held-out question the model writes a cited answer. The rule checks (citations, invented numbers and codes) and a judge model (prompt `prompts/eval/faithfulness.v1.txt`) score it: faithfulness, answers the question, and the **hallucination rate** (an answer where a rule failed or the judge found an unsupported statement). About two model calls per question. |
| Live tracking | `python scripts/eval_answers.py --tracking-days 7` | From the Copilot's own trace rows: how many answers passed the verifier first time, passed after a retry, or were rejected and replaced by "no source". Needs no extra model calls. |

Options for the first two: `--limit 10`, `--split dev|test`, `--save report.json`.

Notes:
- The verifier outcome is written by the cited-answer step of the Copilot (`copilot_cited` runs). Those runs are now also
  metered, so their tokens and cost count towards `budget.per_day` once the token prices are set.
- A judge model can be wrong. Treat the hallucination rate as a trend to compare models and prompt changes with, and
  read the flagged answers in `--save` output before trusting a number.
