"""Rules reranker: plain checks a service engineer would make, no model.

Each passage keeps its search score and gets points:
- the fault code the person typed is in the passage
- the passage is for the product being asked about (another product loses points)
- a question about safety prefers the safety procedures (SOP)
- among bulletins the newest version comes first
Then a passage that is a near-copy of a better one is dropped.
"""
import re

IS_FAKE = False

CODE = re.compile(r"\b[A-Z]{1,3}-?\d{2,4}\b")
SAFETY_WORDS = re.compile(r"\b(safe|safety|isolat\w*|lock ?out|tag ?out|ppe|hazard\w*|danger\w*|gas|live|shock"
                          r"|interlock|permit)\b", re.IGNORECASE)
CODE_POINTS = 0.05
PRODUCT_POINTS = 0.02
SAFETY_POINTS = 0.03
NEAR_COPY = 0.9  # share of words two passages have in common


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]{3,}", (text or "").lower()))


def _version_number(version: str | None) -> float:
    found = re.findall(r"\d+", version or "")
    return float(".".join(found[:2])) if found else 0.0


def points(question: str, hit, product_id: str | None = None) -> float:
    score = hit.score
    codes = {c.upper() for c in CODE.findall(question.upper())}
    if codes and any(code in (hit.text or "").upper() for code in codes):
        score += CODE_POINTS
    if product_id and hit.product_id:
        score += PRODUCT_POINTS if hit.product_id == product_id else -PRODUCT_POINTS
    if SAFETY_WORDS.search(question) and hit.doc_type == "sop":
        score += SAFETY_POINTS
    if hit.doc_type == "bulletin":
        score += _version_number(hit.version) * 0.001  # newer bulletin first, a small nudge
    return score


def drop_near_copies(hits: list) -> list:
    kept = []
    for hit in hits:
        mine = _words(hit.text)
        is_copy = False
        for better in kept:
            theirs = _words(better.text)
            if mine and theirs and len(mine & theirs) / min(len(mine), len(theirs)) >= NEAR_COPY:
                is_copy = True
                break
        if not is_copy:
            kept.append(hit)
    return kept


class RulesReranker:
    def rerank(self, question: str, hits: list, top_k: int, product_id: str | None = None) -> list:
        ordered = sorted(hits, key=lambda h: (-points(question, h, product_id), h.chunk_id))
        return drop_near_copies(ordered)[:top_k]


def create() -> RulesReranker:
    return RulesReranker()
