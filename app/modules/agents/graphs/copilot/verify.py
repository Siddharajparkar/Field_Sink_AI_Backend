"""Checks on a Copilot answer (task 184, M1). Plain Python, no model: what cannot be checked is not shown.

Citation rules: every line that states something ends with [S#]; every [S#] is one of the given sources; every number
and code on a line is written in a source that line cites (or in the question itself).

Canaries: restricted documents carry a token `FSA-CANARY-<ROLE>-<8 hex>` (ROLE = the lowest role that may read it;
ingestion task 549 writes them). If a token appears for a caller whose role may not read it, something leaked.
"""
import re

from app.modules.retrieval.service import role_may_read

CANARY = re.compile(r"FSA-CANARY-([A-Za-z]+)-[0-9A-Fa-f]{8}")
_LABEL = re.compile(r"\[S(\d+)\]")
_GROUP = re.compile(r"\[\s*S\d+(?:\s*[,;]\s*S?\d+)+\s*\]")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")
_CODE = re.compile(r"\b[A-Za-z]{1,4}-?\d+[A-Za-z0-9]*\b")
_LIST_MARK = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+")
MIN_WORDS = 3  # shorter lines (headings such as "Steps:") need no citation


def leaked_canary(text: str, role: str, vetted: str = "") -> bool:
    """`vetted` is restricted text the caller was cleared for (certificate held); its tokens are no leak."""
    return any(not role_may_read(role, m.group(1).lower()) and m.group(0) not in vetted
               for m in CANARY.finditer(text or ""))


def remove_canaries(text: str) -> str:
    return re.sub(r"[ \t]*" + CANARY.pattern, "", text or "").strip()


def normalise_labels(answer: str) -> str:
    """[S1, S3] becomes [S1][S3]."""
    return _GROUP.sub(lambda m: "".join(f"[S{n}]" for n in re.findall(r"\d+", m.group(0))), answer)


def labels(answer: str) -> list[int]:
    return list(dict.fromkeys(int(n) for n in _LABEL.findall(answer)))


def _values(text: str) -> set[str]:
    return {v.replace(",", ".") for v in _NUMBER.findall(text)} | {c.upper() for c in _CODE.findall(text)}


def check(answer: str, source_texts: list[str], question: str) -> list[str]:
    """Problems found (empty = the answer may be shown). `source_texts[0]` is [S1]."""
    problems = []
    if not labels(answer):
        problems.append("no citation at all")
    bad = [n for n in labels(answer) if not 1 <= n <= len(source_texts)]
    if bad:
        problems.append("cites sources that do not exist: " + ", ".join(f"S{n}" for n in bad))
    asked = _values(question)
    for line in answer.splitlines():
        cited = [n for n in labels(line) if 1 <= n <= len(source_texts)]
        body = _LIST_MARK.sub("", _LABEL.sub("", line)).strip()
        if not body or body.endswith(":"):
            continue
        if not labels(line):
            if len(body.split()) >= MIN_WORDS or _NUMBER.search(body):
                problems.append(f"no citation on the line: {body[:60]}")
            continue
        known = asked.union(*(_values(source_texts[n - 1]) for n in cited))
        unknown = sorted(_values(body) - known)
        if unknown:
            problems.append("not in the cited source: " + ", ".join(unknown[:5]))
    return problems
