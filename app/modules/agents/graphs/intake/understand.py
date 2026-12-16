"""Reads facts out of the customer's words (task 311). Rules first; the model only fills what the rules cannot see.

Nothing the model says is trusted on its own: a code must be in the customer's own text, a fault must be in the
catalogue, the description is the customer's wording, and "no safety risk" only ever comes from the customer.
If the model fails or answers nonsense the graph still works: it just asks one question more.
"""
import json
import logging
import re
from itertools import pairwise
from pathlib import Path

log = logging.getLogger(__name__)

PROMPTS = Path(__file__).resolve().parents[5] / "prompts" / "intake"
PROMPT_VERSION = "intake.v1"
INTENTS = ("report_fault", "ticket_status", "other")

# Words that say nothing about WHAT is wrong.
GENERIC = frozenset(["a", "an", "and", "any", "are", "asset", "assistance", "at", "be", "been", "broke", "broken", "can", "code", "create", "device", "equipment", "error", "fault", "faulty", "for", "from", "get", "good", "has", "have", "having", "hello", "help", "hey", "hi", "i", "in", "is", "issue", "it", "its", "just", "log", "machine", "me", "morning", "my", "need", "new", "no", "not", "number", "of", "on", "one", "open", "our", "please", "problem", "problems", "raise", "report", "serial", "some", "something", "sir", "team", "thanks", "the", "there", "this", "ticket", "to", "unit", "want", "we", "with", "would", "wrong", "yes", "you", "your", "afternoon", "evening"])

STATUS = re.compile(r"\b(status|update on|progress|any news|when will|where is|my (open )?tickets?|existing ticket)\b", re.IGNORECASE)
NEW_TICKET = re.compile(r"\b(new|raise|create|open|log|report|register)\b.{0,20}\b(ticket|fault|problem|issue|complaint)\b", re.IGNORECASE)
FAULT_WORD = re.compile(r"\b(broken?|fault\w*|problem|issue|error|fail\w*|stuck|nois\w+|leak\w*|alarm|not \w+ing)\b", re.IGNORECASE)
QUESTION = re.compile(r"\?\s*$|^\W*(how|what|who|why|can you|do you|could you)\b", re.IGNORECASE)
NO_CODE = re.compile(r"\b(no|without( an?| any)?|(not|n'?t) (show|display|see|have|giv)\w*( an?| any)?)\s+"
                     r"((error|fault) )?(codes?|error messages?)\b"
                     r"|\b(codes?|error messages?)( is| are)? (not shown|not displayed|none|blank)\b", re.IGNORECASE)
NAMED_CODE = re.compile(r"\b(?:error|fault|code)s?(?:\s+(?:code|is|says|shows|no\.?|number))*\s*[:#]?\s*"
                        r"([A-Z]{0,4}-?\d{2,5}[A-Z]?)\b", re.IGNORECASE)
ANY_CODE = re.compile(r"\b([A-Z]{1,4}-?\d{1,5}[A-Z]?|\d{2,5})\b", re.IGNORECASE)
HAZARD = re.compile(r"\b(smok(e|es|ing)|fire|flames?|burn(s|t|ed|ing)?|spark(s|ed|ing)?|electr(ic|ical) shocks?|"
                    r"shocked|electrocut\w+|radiation|explo\w+|injur\w+|hurt|unsafe|dangerous|hazard(ous)?|"
                    r"gas leak|leaking gas|exposed wir\w+|live wire)\b", re.IGNORECASE)
NEGATED = re.compile(r"(\b(no|not|without|never|any)|n'?t)\s+(\w+ or )?((a|an|any|visible|signs? of|been) )*$"
                     r"|\b(nobody|no ?one|none)\s+((is|was|were|has|have|got|been|could|be|will) )*$", re.IGNORECASE)
OUT_OF_USE = re.compile(r"\b(completely|totally|fully|entirely)\s+(down|dead|out|off|unusable|stopped)\b"
                        r"|\bout of (use|service|order)\b|\b(unusable|stopped working|not working at all)\b"
                        r"|\b(won'?t|will not|doesn'?t|does not|cannot|can'?t) (start|turn on|power on|switch on|be used)\b", re.IGNORECASE)
STILL_WORKS = re.compile(r"\b(still|partly|partially) (\w+ )?(works?|working|runs?|running|usable|in use|operational)\b"
                         r"|\bnot (completely|totally|fully|entirely|out of)\b|\bcan still\b", re.IGNORECASE)
YES = re.compile(r"^\W*(yes|yeah|yep|yup|y|correct|confirm|confirmed|ok|okay|sure|go ahead|looks good|that'?s right)"
                 r"(\W+(please|thanks|thank you|correct|confirm|create it|go ahead|create the ticket))*\W*$", re.IGNORECASE)
STARTS_YES = re.compile(r"^\W*(yes|yeah|yep|yup|y)\b", re.IGNORECASE)
STARTS_NO = re.compile(r"^\W*(no|nope|n|none|nobody|nothing)\b", re.IGNORECASE)
BARE_NO = re.compile(r"^\W*(no|nope|n)(\W+(thanks|thank you))?\W*$", re.IGNORECASE)
UNSURE = re.compile(r"\b(not sure|unsure|no idea|don'?t know|do not know|maybe|possibly|perhaps|might)\b", re.IGNORECASE)
SAFE = re.compile(r"\b(it is|it'?s|is|all|everyone is) (safe|fine)\b|\bno (safety )?(risk|danger)\b"
                  r"|\bnot (dangerous|unsafe|a (safety )?risk)\b", re.IGNORECASE)
CANCEL = re.compile(r"^\W*(please\s+)?(cancel|stop|forget it|never ?mind)(\s+(it|this|that|please|the ticket))*\W*$", re.IGNORECASE)


def prompt(name: str) -> str:
    return (PROMPTS / f"{name}.v1.txt").read_text(encoding="utf-8").strip()


def ask_model(llm, name: str, content: str) -> dict:
    """One JSON answer from the model, or {} when it fails or the answer is not a JSON object."""
    try:
        raw = llm.complete([{"role": "system", "content": prompt(name)}, {"role": "user", "content": content}]).text
        found = re.search(r"\{.*\}", raw, re.DOTALL)
        answer = json.loads(found.group()) if found else {}
        return answer if isinstance(answer, dict) else {}
    except Exception as exc:  # noqa: BLE001 - the customer is asked directly instead
        log.warning("intake prompt %s failed: %s", name, type(exc).__name__)
        return {}


def compact(value: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", value.upper())


def is_cancel(text: str) -> bool:
    return bool(CANCEL.match(text))


def _content_words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z']+", text.lower()) if len(w) > 1} - GENERIC


# ---------------- intent ----------------
def rule_intent(text: str) -> str:
    if STATUS.search(text) and not NEW_TICKET.search(text):
        return "ticket_status"
    if any(p.search(text) for p in (NEW_TICKET, HAZARD, OUT_OF_USE, NAMED_CODE, FAULT_WORD)):
        return "report_fault"
    return "report_fault" if len(_content_words(text)) >= 3 and not QUESTION.search(text) else "other"


def intent(llm, text: str) -> str:
    answer = ask_model(llm, "intent", text).get("intent")
    return answer if answer in INTENTS else rule_intent(text)


# ---------------- asset ----------------
def _names(asset: dict) -> list[str]:
    return [v for v in (asset["asset_id"], asset["serial_no"], asset.get("qr_code")) if v]


def names_id(text: str, value: str) -> bool:
    """The text contains this id, whatever the case and with or without its dashes."""
    flexible = "-?".join(re.escape(part) for part in value.split("-"))
    return re.search(rf"(?<![A-Za-z0-9]){flexible}(?![A-Za-z0-9])", text, re.IGNORECASE) is not None


def assets_named(text: str, assets: list[dict]) -> list[dict]:
    """The customer's assets that the text names by id, serial number or QR code; otherwise by model name."""
    by_id = [a for a in assets if any(names_id(text, n) for n in _names(a))]
    if by_id:
        return by_id
    squeezed = compact(text)
    return [a for a in assets if compact(a["model_name"]) in squeezed or compact(a["model_id"]) in squeezed]


def unknown_identifier(text: str, assets: list[dict]) -> bool:
    """The text names some serial number or asset id, and it is none of the customer's."""
    known = [compact(v) for a in assets for v in (*_names(a), a["model_name"], a["model_id"])]
    tokens = re.findall(r"\b(?=[A-Za-z0-9-]*\d)[A-Za-z0-9]+(?:-[A-Za-z0-9]+)+\b", text)
    return any(len(compact(t)) >= 6 and not any(compact(t) in k for k in known) for t in tokens)


# ---------------- error code ----------------
def known_code(text: str, faults: list[dict]) -> dict | None:
    """The first fault of this model whose code is in the text ("PH-102", "ph102" and "PH 102" are the same)."""
    tokens = [compact(t) for t in re.findall(r"[A-Za-z0-9-]+", text)]
    seen = tokens + [a + b for a, b in pairwise(tokens)]
    by_code = {compact(f["code"]): f for f in faults}
    return next((by_code[t] for t in seen if t in by_code), None)


def unlisted_code(text: str, *, asked: bool) -> str | None:
    """Something that looks like a code but is not in the catalogue. Asked: any code-like word; else only "error X"."""
    found = NAMED_CODE.search(text) or (ANY_CODE.search(text) if asked else None)
    return found.group(1).upper() if found else None


# ---------------- problem, safety, outage ----------------
def describes_problem(text: str, asset: dict | None = None) -> bool:
    skip = set()
    if asset:
        for value in (*_names(asset), asset["model_name"], asset["model_id"]):
            skip |= set(re.findall(r"[a-z']+", value.lower()))
    return len(_content_words(text) - skip) >= 2


def says_something(text: str) -> bool:
    """For a direct answer to "what is wrong?": one meaningful word is enough ("rattling")."""
    return bool(_content_words(text))


def hazard(text: str) -> bool:
    """A dangerous word that is not denied ("no smoke"). A false alarm only raises the priority, and is shown back."""
    return any(not NEGATED.search(text[:m.start()]) for m in HAZARD.finditer(text))


def safety_answer(text: str) -> bool | None:
    """The answer to "could anyone be hurt?". Not sure counts as yes. None: ask again."""
    if hazard(text) or UNSURE.search(text) or STARTS_YES.match(text):
        return True
    return False if STARTS_NO.match(text) or SAFE.search(text) else None


def outage(text: str) -> bool | None:
    if STILL_WORKS.search(text):
        return False
    return True if OUT_OF_USE.search(text) else None


def extract(llm, text: str) -> dict:
    """What the model sees in free text. Only positive findings are used."""
    answer = ask_model(llm, "extract", text)
    code = answer.get("error_code")
    code_in_text = isinstance(code, str) and compact(code) and compact(code) in compact(text)
    return {"describes_problem": answer.get("describes_problem") is True,
            "error_code": code.strip().upper() if code_in_text else None,
            "no_code": answer.get("no_code_shown") is True,
            "safety_risk": answer.get("safety_risk") is True,
            "full_outage": answer.get("full_outage") is True}


def suggest_fault(llm, description: str, faults: list[dict]) -> dict | None:
    """A likely fault for a problem without a known code. Only a fault that is in the catalogue counts."""
    if not faults:
        return None
    listed = "\n".join(f"{f['fault_id']}: {f.get('title') or f['code']}" for f in faults)
    wanted = ask_model(llm, "suggest_fault", f"Known faults:\n{listed}\n\nDescription:\n{description}").get("fault_id")
    return next((f for f in faults if f["fault_id"] == wanted), None)
