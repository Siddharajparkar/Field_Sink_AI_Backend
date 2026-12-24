"""Engineer Copilot graph: answer a question about one job from the database and the knowledge base only.

gather is done by the caller (facts.py and retrieval); the graph is pure: compose writes the answer from those
facts, verify makes sure it rests on something. A real model (ADAPTERS__LLM=azure) words the answer from the same
facts; without one the facts are listed as they are.
"""

from langgraph.graph import END, START, StateGraph

from app.core import prompts
from app.modules.agents.state import BaseState
from app.modules.agents.tracing import metered, traced

PROMPT = "copilot/answer.md"
NOTHING = ("I have no record that answers this. Check the machine's manual or ask your service lead. "
           "Do not guess on a safety step.")


class CopilotState(BaseState, total=False):
    question: str
    facts: dict  # facts.job_facts
    sections: list[dict]  # {"doc_type", "title", "text"} from the knowledge base
    history: list[dict]  # the conversation so far: {"role": "user"|"assistant", "content"}
    use_model: bool
    safety_verbatim: bool


def _wants(question: str, *words: str) -> bool:
    return any(w in question.lower() for w in words)


def factual_answer(question: str, facts: dict) -> str:
    job, fault = facts.get("job"), facts.get("fault")
    if not job:
        return ""
    lines = [f"{job.get('model_name') or 'Equipment'} (serial {job.get('serial_no')}): {job['summary']}"]
    if facts.get("earlier_work"):  # a reopened ticket: what was done before, whatever is asked
        lines.append("Earlier work on this ticket (the customer says the problem is not solved):\n" + facts["earlier_work"])
    if job.get("description") and _wants(question, "customer", "said", "report", "problem", "detail"):
        lines.append("The customer told us:\n" + job["description"])
    if not fault:
        lines.append("No fault code is identified for this job yet. Tell me the code on the screen.")
        return "\n".join(lines)
    lines.append(f"Fault {fault['code']}: {fault['title']} (severity {fault['severity']}).")
    everything = not _wants(question, "part", "stock", "cause", "fix", "history", "before", "hour", "long")
    if (everything or _wants(question, "cause", "fix", "repair")) and facts.get("causes"):
        lines.append("Likely causes and fixes:")
        lines += [f"{i}. {c['description']} -> {c['typical_fix']}" for i, c in enumerate(facts["causes"][:3], 1)]
    if (everything or _wants(question, "part", "stock", "spare")) and facts.get("parts"):
        lines.append("Parts:")
        lines += [f"- {p['part_no']} {p['name']} (in stock: {p['in_stock']})" for p in facts["parts"]]
    advice = facts.get("advice") or {}
    if advice.get("already_tried"):  # said first and never left out: it must not be proposed again
        lines.append("Already tried on this job, did not work:")
        lines += [f"- {t['fix']}" for t in advice["already_tried"]]
    if advice.get("pitfalls"):  # lessons the lead approved: a fix that looked right but was not
        lines.append("Known pitfalls with this fault:")
        lines += [f"- {p['text']}" for p in advice["pitfalls"]]
    tried = {t["case_id"] for t in advice.get("already_tried") or []}
    proven = [c for c in advice.get("worked") or [] if c["case_id"] not in tried]
    if proven and (everything or _wants(question, "fix", "repair", "history", "before", "similar")):
        best = proven[0]
        lines.append(f"Fix that worked before ({best['successes']} confirmed, seen {best['occurrences']} time(s)): "
                     f"{best['fix']}")
    if _wants(question, "history", "before", "previous", "similar") and facts.get("history"):
        lines.append("Past repairs of this fault:")
        lines += [f"- {h['fix']}" for h in facts["history"]]
    if _wants(question, "hour", "long", "time") and job.get("est_hours") is not None:
        lines.append(f"Estimated time: {float(job['est_hours']):g} hours.")
    return "\n".join(lines)


def build(llm, checkpointer=None):
    llm = metered(llm)

    def step(state: CopilotState, name: str, **changes) -> CopilotState:
        return {**changes, "path": [*state.get("path", []), name]}

    def compose(state: CopilotState) -> CopilotState:
        question = state.get("question") or state.get("input", "")
        answer = factual_answer(question, state.get("facts") or {})
        sections = state.get("sections") or []
        if state.get("use_model"):  # a real model answers every question itself, like a colleague would
            material = answer + "\n\n" + "\n\n".join(s["text"] for s in sections)
            talk = [m for m in state.get("history") or [] if m.get("role") in ("user", "assistant")]
            answer = llm.complete([
                {"role": "system", "content": prompts.load(PROMPT)}, *talk,
                {"role": "user", "content": f"FACTS ABOUT THIS JOB:\n{material.strip() or '(none recorded)'}"
                                            f"\n\nQUESTION:\n{question}"}]).text
        return step(state, "compose", output=answer)

    def verify(state: CopilotState) -> CopilotState:
        answer, verbatim = state.get("output") or "", False
        safety = [s for s in state.get("sections") or [] if s.get("doc_type") == "sop"]
        if safety:  # a safety procedure is quoted word for word, never reworded
            answer = f"Safety procedure ({safety[0].get('title')}):\n{safety[0]['text']}\n\n{answer}".strip()
            verbatim = True
        return step(state, "verify", output=answer or NOTHING, safety_verbatim=verbatim)

    graph = StateGraph(CopilotState)
    previous = START
    for name, node in (("compose", compose), ("verify", verify)):
        graph.add_node(name, traced(name, node))
        graph.add_edge(previous, name)
        previous = name
    graph.add_edge(previous, END)
    return graph.compile(checkpointer=checkpointer)
