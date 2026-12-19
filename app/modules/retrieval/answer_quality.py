"""Answer quality (RAG and LLM evaluation): is the answer built from the retrieved passages, and how often do the
Copilot's own checks stop an answer in production?

evaluate(): for each held-out question, search as the lead, write a cited answer with the same prompt the Copilot uses,
run the rule checks (verify.check), then ask a judge model whether every statement is in the sources. Needs a real model
for real numbers (ADAPTERS__LLM=azure); the judge is the same model unless another is passed.

tracked(): reads the trace rows the Copilot already writes (agent_steps, node cited_answer) and counts how often the
verifier passed an answer, needed a second try, or rejected it. No new table.
"""
import json
import re
from collections.abc import Callable

from sqlalchemy import Engine, text

from app.core import prompts
from app.db.rls import RlsContext, rls_transaction
from app.modules.agents.graphs.copilot import verify
from app.modules.retrieval.service import search

ANSWER_PROMPT = "copilot/cited_answer.v1.txt"
JUDGE_PROMPT = "eval/faithfulness.v1.txt"
NO_SOURCE_MARK = "NO_RELIABLE_SOURCE"


def _numbered(sources: list[dict]) -> str:
    return "\n\n".join(f"[S{i}] (section {s.get('section_ref') or '-'})\n{s['text']}" for i, s in enumerate(sources, 1))


def parse_verdict(reply: str) -> dict | None:
    """The judge's JSON, or None when it cannot be read (counted as 'not judged', never as faithful)."""
    found = re.search(r"\{.*\}", reply or "", flags=re.DOTALL)
    if not found:
        return None
    try:
        data = json.loads(found.group(0))
        unsupported = [str(x) for x in data.get("unsupported", [])]
        return {"faithful": data["faithful"] is True and not unsupported, "unsupported": unsupported,
                "answers_the_question": data.get("answers_the_question") is True}
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


def judge(llm, question: str, sources: list[dict], answer: str, prompt: str | None = None) -> tuple[dict | None, int]:
    """(verdict, tokens used)."""
    system = prompt or prompts.load(JUDGE_PROMPT)
    user = f"Question: {question}\n\nSources:\n{_numbered(sources)}\n\nAnswer:\n{answer}"
    result = llm.complete([{"role": "system", "content": system}, {"role": "user", "content": user}])
    return parse_verdict(result.text), result.tokens_in + result.tokens_out


def _rate(part: int, whole: int) -> float:
    return round(part / whole, 3) if whole else 0.0


def evaluate(engine: Engine | None, embedder, llm, questions: list[dict], *, judge_llm=None, top_k: int = 5,
             searcher: Callable | None = None, answer_prompt: str | None = None, judge_prompt: str | None = None) -> dict:
    """Score the answers to `questions` (quality.load_questions). `searcher(question) -> [chunk]` is for tests."""
    judge_llm = judge_llm or llm
    lead = RlsContext(role="lead", user_id="answer-check")
    find = searcher or (lambda q: search(engine, lead, q["question"], embedder, top_k=top_k,
                                         product_hint=q.get("model_id")))
    system = answer_prompt or prompts.load(ANSWER_PROMPT)
    rows, tokens = [], 0
    for q in questions:
        hits = find(q)
        sources = [{"text": verify.remove_canaries(h.text), "section_ref": h.section_ref} for h in hits]
        row = {"ticket_id": q["ticket_id"], "question": q["question"], "status": "no_source", "problems": [],
               "faithful": None, "unsupported": [], "answers_the_question": None}
        if sources:
            made = llm.complete([{"role": "system", "content": system},
                                 {"role": "user", "content": f"Question: {q['question']}\n\nSources:\n{_numbered(sources)}"}])
            tokens += made.tokens_in + made.tokens_out
            answer = verify.normalise_labels(made.text.strip())
            if answer and NO_SOURCE_MARK not in answer:
                problems = verify.check(answer, [s["text"] for s in sources], q["question"])
                verdict, used = judge(judge_llm, q["question"], sources, answer, judge_prompt)
                tokens += used
                row.update(status="answered", problems=problems, answer=answer)
                if verdict:
                    row.update(faithful=verdict["faithful"], unsupported=verdict["unsupported"],
                               answers_the_question=verdict["answers_the_question"])
        rows.append(row)
    answered = [r for r in rows if r["status"] == "answered"]
    judged = [r for r in answered if r["faithful"] is not None]
    flagged = [r for r in answered if r["problems"] or r["faithful"] is False]
    return {
        "questions": len(rows),
        "answered": len(answered),
        "no_source_rate": _rate(len(rows) - len(answered), len(rows)),
        "rule_check_fail_rate": _rate(sum(bool(r["problems"]) for r in answered), len(answered)),
        "judged": len(judged),
        "faithfulness_rate": _rate(sum(r["faithful"] for r in judged), len(judged)),
        "answers_the_question_rate": _rate(sum(bool(r["answers_the_question"]) for r in judged), len(judged)),
        "hallucination_rate": _rate(len(flagged), len(answered)),
        "tokens": tokens,
        "flagged": [r["ticket_id"] for r in flagged],
        "rows": rows,
    }


_TRACK = text("""
    SELECT detail->'notes'->>'verifier' AS verdict, count(*) AS n,
           count(*) FILTER (WHERE (detail->'notes'->>'attempts')::int > 1) AS retried
    FROM app.agent_steps
    WHERE node = 'cited_answer' AND detail->'notes'->>'verifier' IS NOT NULL
      AND created_at >= now() - make_interval(days => :days)
    GROUP BY 1""")


def tracked(engine: Engine, days: int = 7) -> dict:
    """How the answer verifier did over the last `days` days. `caught_rate` is the share of answers that failed the
    checks at least once (a hallucination caught before the engineer saw it); `rejected_rate` the share that failed twice
    and was replaced by 'no source'."""
    with rls_transaction(engine, RlsContext.system()) as conn:
        rows = conn.execute(_TRACK, {"days": days}).all()
    passed = sum(r.n for r in rows if r.verdict == "passed")
    rejected = sum(r.n for r in rows if r.verdict == "rejected")
    retried_then_passed = sum(r.retried for r in rows if r.verdict == "passed")
    total = passed + rejected
    return {"days": days, "answers_checked": total, "passed_first_try": passed - retried_then_passed,
            "passed_after_retry": retried_then_passed, "rejected": rejected,
            "caught_rate": _rate(retried_then_passed + rejected, total), "rejected_rate": _rate(rejected, total)}


def summary(report: dict) -> str:
    lines = [
        f"{report['questions']} questions, {report['answered']} answered, no source {report['no_source_rate']:.0%}",
        f"rule checks failed on {report['rule_check_fail_rate']:.0%} of answers",
        (f"judge: faithful {report['faithfulness_rate']:.0%}, answers the question "
         f"{report['answers_the_question_rate']:.0%} (of {report['judged']} judged)"),
        ("hallucination rate (rule check failed or judge found an unsupported statement): "
         f"{report['hallucination_rate']:.0%}"),
        f"tokens used: {report['tokens']}",
    ]
    return "\n".join(lines)
