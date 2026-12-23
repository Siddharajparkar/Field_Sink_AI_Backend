"""Fake LLM: deterministic, no network. Pass scripted replies for graph tests."""
import json

from app.providers.llm.interface import LLMResult

IS_FAKE = True
ESTIMATE_MARK = "You work out a repair estimate"
ASSIGN_MARK = "You assign field service jobs to engineers"
SCOPE_MARK = "You decide whether a message to a field service assistant"


class FakeLLM:
    def __init__(self, replies: list[str] | None = None):
        self.replies = list(replies or [])
        self.calls: list[list[dict]] = []

    def complete(self, messages: list[dict], *, model: str | None = None) -> LLMResult:
        self.calls.append(messages)
        last = next((_text(m["content"]) for m in reversed(messages) if m["role"] == "user"), "")
        text = self.replies.pop(0) if self.replies else (_estimate_steps(messages) or _assignment(messages) or _scope(messages) or f"FAKE-LLM: {last[:200]}")
        return LLMResult(text=text, tokens_in=sum(len(_text(m["content"]).split()) for m in messages),
                         tokens_out=len(text.split()))


def _assignment(messages: list[dict]) -> str | None:
    """A stand-in for the model that chooses the engineer (prompt dispatch/choose.md): the nearest one. It only keeps
    tests and a laptop without Azure moving; it is not the assignment judgement."""
    if not messages or ASSIGN_MARK not in _text(messages[0].get("content")):
        return None
    asked = json.loads(_text(messages[1].get("content")))
    nearest = min(asked["candidates"], key=lambda c: (c.get("distance_km") is None, c.get("distance_km") or 0,
                                                     c["engineer_id"]))
    return json.dumps({"engineer_id": nearest["engineer_id"], "why": "Stand-in choice: the nearest free engineer."})


def _scope(messages: list[dict]) -> str | None:
    """A stand-in for the scope check (prompt scope/check.md). It cannot judge, so only the plainly unrelated words the
    chat rules already know are refused."""
    if not messages or SCOPE_MARK not in _text(messages[0].get("content")):
        return None
    said = json.loads(_text(messages[1].get("content")))["message"].lower()
    plainly_off = any(word in said for word in ("weather", "joke", "cricket", "football", "movie", "recipe"))
    return json.dumps({"scope": "unrelated" if plainly_off else "in"})


def _estimate_steps(messages: list[dict]) -> str | None:
    """A stand-in for a model that works an estimate out step by step with the calculator tools (prompt
    triage/estimate.md). It only plans the calls; the numbers it reports are the ones the tools returned."""
    if ESTIMATE_MARK not in _text(messages[0]["content"]):
        return None
    facts = json.loads(_text(messages[1]["content"]).split("FACTS:\n", 1)[1])
    results = [json.loads(_text(m["content"]).removeprefix("RESULTS: ")) for m in messages
               if m["role"] == "user" and _text(m["content"]).startswith("RESULTS: ")]
    parts = facts["parts"]
    if not results:  # independent steps first
        calls = [{"tool": "sum", "args": {"numbers": facts["hours"]}}]
        calls += [{"tool": "multiply", "args": {"a": p["unit_cost"], "b": p["qty"], "places": 2}} for p in parts]
        return json.dumps({"calls": calls})
    first = [r["result"] for r in results[0]]
    lines = first[1:]
    if len(results) == 1:
        calls = [{"tool": "divide", "args": {"a": first[0], "b": len(facts["hours"]), "places": 2}}]
        if lines:
            calls.append({"tool": "sum", "args": {"numbers": lines, "places": 2}})
        return json.dumps({"calls": calls})
    hours = results[1][0]["result"]
    parts_total = results[1][1]["result"] if lines else 0
    if len(results) == 2:
        return json.dumps({"calls": [{"tool": "multiply", "args": {"a": hours, "b": facts["labour_rate"], "places": 2}}]})
    labour = results[2][0]["result"]
    if len(results) == 3:
        return json.dumps({"calls": [{"tool": "sum", "args": {"numbers": [labour, parts_total], "places": 2}}]})
    total = results[3][0]["result"]
    return json.dumps({"estimate": {"hours": hours, "labour": labour, "parts_total": parts_total, "total": total,
                                    "parts": [{"part_no": p["part_no"], "total": t} for p, t in zip(parts, lines)]}})


def _text(content) -> str:
    """The words of a message; picture parts are ignored."""
    if isinstance(content, str):
        return content
    return " ".join(part.get("text", "") for part in content if part.get("type") == "text")


def create() -> FakeLLM:
    return FakeLLM()
