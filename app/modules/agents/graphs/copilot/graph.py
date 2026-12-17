"""Engineer Copilot graph: answer a question about one job from the database and the knowledge base only.

gather is done by the caller (facts.py and retrieval); the graph is pure: compose writes the answer from those
facts, verify makes sure it rests on something. A real model (ADAPTERS__LLM=azure) words the answer from the same
facts; without one the facts are listed as they are.
"""
from pathlib import Path

from langgraph.graph import END, START, StateGraph

from app.modules.agents.state import BaseState
from app.modules.agents.tracing import metered, traced

PROMPT = Path(__file__).resolve().parents[5] / "prompts" / "copilot" / "answer.md"
NOTHING = ("I have no record that answers this. Check the machine's manual or ask your service lead. "
           "Do not guess on a safety step.")


class CopilotState(BaseState, total=False):
    question: str
    facts: dict  # facts.job_facts
    sections: list[dict]  # {"doc_type", "title", "text"} from the knowledge base
    use_model: bool
    safety_verbatim: bool


def _wants(question: str, *words: str) -> bool:
    return any(w in question.lower() for w in words)


def factual_answer(question: str, facts: dict) -> str:
    job, fault = facts.get("job"), facts.get("fault")
    if not job:
        return ""
    if _wants(question, "my job", "other job", "my work", "my schedule"):
        listed = [f"- {j['wo_id']}: {j['summary']} ({j['status']}, {j.get('priority') or 'medium'})"
                  for j in facts.get("my_jobs") or []]
        return "\n".join(["Your open jobs:", *listed]) if listed else "You have no open jobs."
    lines = [f"{job.get('model_name') or 'Equipment'} (serial {job.get('serial_no')}): {job['summary']}"]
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
        if state.get("use_model") and (answer or sections):
            material = answer + "\n\n" + "\n\n".join(s["text"] for s in sections)
            answer = llm.complete([
                {"role": "system", "content": PROMPT.read_text(encoding="utf-8")},
                {"role": "user", "content": f"FACTS:\n{material}\n\nQUESTION:\n{question}"}]).text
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
