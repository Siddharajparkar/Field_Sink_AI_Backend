"""An answer shown as parts the engineer can use: numbered steps, a safety warning, the sources and follow-up questions.

The parts are read from the answer that was already written (and checked), never produced by another model call, so
they cannot say anything the answer did not. An answer without steps or a warning has only its text and the follow-ups.
The follow-up questions come from the setting `copilot.follow_ups`.
"""
import re

STEP = re.compile(r"^\s*(\d{1,2})[.)]\s+(\S.*)$")
BULLET = re.compile(r"^\s*[-*\u2022]\s+(\S.*)$")
WARNING = re.compile(r"^\s*(warning|caution|danger|safety)\s*[:\-]\s*(\S.*)$", re.IGNORECASE)


def build(text: str, citations: list[dict], safety_verbatim: bool, follow_ups: list[str]) -> list[dict]:
    parts: list[dict] = []
    run: list[str] = []
    kind = ""

    def flush() -> None:
        nonlocal run, kind
        if run:
            parts.append({"type": kind, "items": run})
        run, kind = [], ""

    paragraph: list[str] = []

    def flush_text() -> None:
        nonlocal paragraph
        if paragraph:
            parts.append({"type": "text", "text": " ".join(paragraph)})
        paragraph = []

    for line in (text or "").splitlines():
        if (m := STEP.match(line)) or (m := BULLET.match(line)):
            flush_text()
            wanted = "steps" if STEP.match(line) else "bullets"
            if kind != wanted:
                flush()
                kind = wanted
            run.append(m.group(m.lastindex).strip())
        elif m := WARNING.match(line):
            flush()
            flush_text()
            parts.append({"type": "warning", "text": m.group(2).strip()})
        elif line.strip():
            flush()
            paragraph.append(line.strip())
        else:
            flush()
            flush_text()
    flush()
    flush_text()
    if safety_verbatim and not any(p["type"] == "warning" for p in parts):
        parts.insert(0, {"type": "warning", "text": "This is an official safety procedure, shown as written."})
    if citations:
        parts.append({"type": "sources", "items": [
            {"doc_id": c.get("doc_id"), "title": c.get("title") or c.get("doc_id"), "section_ref": c.get("section_ref")}
            for c in citations]})
    if follow_ups:
        parts.append({"type": "follow_ups", "items": list(follow_ups)})
    return parts
