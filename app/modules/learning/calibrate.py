"""Choosing the duplicate threshold (task 635) from pairs made out of the cases we already have.

A "same" pair is a case against a reworded copy of itself; a "different" pair is two different cases. The strict
choice is the lowest threshold at which no different pair would be merged.
"""
import math

from app.modules.learning.service import cosine
from app.providers.embedder.interface import EmbedderPort


def pairs(texts: list[str]) -> list[tuple[str, str, bool]]:
    made = []
    for i, body in enumerate(texts):
        lines = [x for x in body.split("\n") if x.strip()]
        made.append((body, " ".join(reversed(lines)).lower(), True))
        made += [(body, other, False) for other in texts[i + 1:] if other != body]
    return made


def suggest(labelled: list[tuple[str, str, bool]], embedder: EmbedderPort) -> dict:
    """{"threshold", "same_found", "same_total", "different_total"}. threshold is None without both kinds of pair."""
    scored = []
    for a, b, same in labelled:
        va, vb = embedder.embed([a, b])
        scored.append((cosine(va, vb), same))
    same = [s for s, is_same in scored if is_same]
    different = [s for s, is_same in scored if not is_same]
    if not same or not different:
        return {"threshold": None, "same_found": 0, "same_total": len(same), "different_total": len(different)}
    threshold = min(1.0, max(0.5, math.floor(max(different) * 1000 + 1) / 1000))  # never looser than a half
    return {"threshold": threshold, "same_found": sum(s >= threshold for s in same), "same_total": len(same),
            "different_total": len(different)}
