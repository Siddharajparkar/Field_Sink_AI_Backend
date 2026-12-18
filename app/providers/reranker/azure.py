"""Model reranker: the rules first, then the selected model (Azure OpenAI in production) scores the top 10.

If the model is slow, fails or answers something that is not a list of scores, the rules order is kept, so a
model problem never breaks the search. The time limit is RERANK_SECONDS.
"""
import json
import logging
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as TooSlow

from app.core import prompts
from app.providers.reranker.rules import RulesReranker

IS_FAKE = False
log = logging.getLogger(__name__)
PROMPT = "retrieval/rerank.v1.txt"
LOOK_AT = 10
RERANK_SECONDS = 4.0


class ModelReranker:
    def __init__(self, llm=None, seconds: float = RERANK_SECONDS):
        self.llm = llm
        self.seconds = seconds
        self.rules = RulesReranker()

    def _model(self):
        if self.llm is None:
            from app.providers import registry  # here, so the registry can load this file first

            self.llm = registry.get_adapter("llm")
        return self.llm

    def _scores(self, question: str, hits: list) -> list[float] | None:
        passages = "\n\n".join(f"[{n}] {h.text[:600]}" for n, h in enumerate(hits, start=1))
        reply = self._model().complete([
            {"role": "system", "content": prompts.load(PROMPT)},
            {"role": "user", "content": f"QUESTION:\n{question}\n\nPASSAGES:\n{passages}"}]).text
        start, end = reply.find("["), reply.rfind("]")
        try:
            scores = json.loads(reply[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            return None
        if not isinstance(scores, list) or len(scores) != len(hits):
            return None
        try:
            return [float(s) for s in scores]
        except (TypeError, ValueError):
            return None

    def rerank(self, question: str, hits: list, top_k: int, product_id: str | None = None) -> list:
        ordered = self.rules.rerank(question, hits, len(hits), product_id)
        head, tail = ordered[:LOOK_AT], ordered[LOOK_AT:]
        if len(head) < 2:
            return ordered[:top_k]
        pool = ThreadPoolExecutor(max_workers=1)
        try:
            scores = pool.submit(self._scores, question, head).result(timeout=self.seconds)
        except TooSlow:
            log.warning("the reranking model took longer than %s s; the rules order is used", self.seconds)
            scores = None
        except Exception:
            log.exception("the reranking model failed; the rules order is used")
            scores = None
        finally:
            pool.shutdown(wait=False)
        if scores is None:
            return ordered[:top_k]
        rescored = [h for _, _, h in sorted(zip(scores, range(len(head)), head, strict=True),
                                            key=lambda x: (-x[0], x[1]))]
        return (rescored + tail)[:top_k]


def create() -> ModelReranker:
    return ModelReranker()
