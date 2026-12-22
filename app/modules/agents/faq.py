"""A customer's general question is answered from public documents only (task 381)."""
import logging
import re

from sqlalchemy import Engine

from app.db.rls import RlsContext
from app.modules.retrieval.service import search
from app.providers import registry as providers

log = logging.getLogger(__name__)
_QUESTION = re.compile(r"^\W*(how|what|when|where|which|who|why|can|could|do|does|is|are|should)\b.*\?\s*$",
                       re.IGNORECASE | re.DOTALL)


_TROUBLE = re.compile(r"\b(not|no longer|broken|stopped|leak\w*|nois\w*|error|fault|fail\w*|won't|isn't|doesn't|cannot|can't)\b",
                      re.IGNORECASE)
_FILLER = frozenset(["how", "what", "when", "where", "which", "who", "why", "can", "could", "do", "does", "is", "are", "should", "the", "a", "an", "i", "my", "me", "we", "our", "it", "its", "to", "of", "on", "in", "for", "and", "or", "often", "much", "many", "have", "need", "please", "there", "this", "that", "with", "be"])


def is_question(message: str) -> bool:
    """A general question, not the report of something that is wrong."""
    return bool(_QUESTION.match(message)) and not _TROUBLE.search(message)


_ASKING = re.compile(r"^\W*(please\s+|can you\s+|could you\s+)?(explain|describe|define|tell me|teach me|help me understand|"
                     r"give me|summari[sz]e|what|why|how|when|where|which|who|is|are|does|do|should|can|could)\b", re.IGNORECASE)


def asks(message: str, assets: list[dict] | None = None) -> bool:
    """The customer wants something explained or looked up, rather than reporting a fault. One that names their own
    machine and says it is not working is a fault report even when it is worded as a question."""
    text = message.strip()
    if not (_ASKING.match(text) or text.endswith("?")):
        return False
    from app.modules.agents.graphs.intake import rules

    return not (_TROUBLE.search(text) and rules.find_asset([text], assets or []))


def answer(engine: Engine, ctx: RlsContext, message: str) -> str | None:
    """A quoted passage with its source, or None when the message is no question or nothing public speaks of it."""
    words = [w for w in re.findall(r"[^\W_]+", message.lower()) if w not in _FILLER]
    if not is_question(message) or not words:
        return None
    try:
        hits = search(engine, ctx, " ".join(words), providers.get_adapter("embedder"), top_k=5)
    except Exception:
        log.warning("faq search failed", exc_info=True)
        return None
    for hit in hits:
        if hit.keyword_rank is not None:  # the words must really be in it, not merely be the nearest passage
            return (f"From \"{hit.title}\":\n{hit.text[:600].strip()}\n\nIf something is not working, "
                    "describe the problem and I will raise a ticket.")
    return None
