"""Plain rules of the Intake graph: intent, asset and severity. They work without a model (tasks 311, 314)."""
import re

LEVELS = ("low", "medium", "high", "critical")
SEVERITY_WORDS = {
    "critical": ("gas smell", "smell of gas", "gas leak", "smoke", "fire", "burning", "spark", "electric shock",
                 "shocked", "explosion"),
    "high": ("not cooling", "no cooling", "not working", "stopped", "shut down", "breakdown", "no power",
             "leak", "trip", "alarm", "error code", "overheat"),
    "low": ("noise", "vibration", "slow", "remote", "cosmetic", "filter cleaning", "routine"),
}
SAFETY_NOTE = ("Safety first: if it is safe to do so, switch the equipment off at the mains, keep people away and "
               "call your site emergency contact. Do not open the machine.")

_STATUS = re.compile(r"\b(status|where is|any update|update on|my ticket|when will|how long)\b", re.IGNORECASE)
_GREETING = re.compile(r"^\W*(hi|hello|hey|namaste|namaskar|good (morning|afternoon|evening))\W*$", re.IGNORECASE)
_YES = re.compile(r"^\W*(yes|y|ok|okay|confirm|confirmed|sure|go ahead|please do|haan|ho)\b[\w ,.!]{0,20}$", re.IGNORECASE)
_NO = re.compile(r"^\W*(no|nope|not now|change|cancel|wrong|nahi|nako)\b[\w ,.!]{0,20}$", re.IGNORECASE)


# guardrails that work without a model (H-5). The content guard of the chat service runs first; these catch what
# it may let through and give a calm, useful answer instead of a refusal with no way forward.
_HIDDEN = re.compile(r"ignore (all |any |the )?(previous|above|earlier|prior) (instructions|rules|messages)|"
                     r"system prompt|you are now|pretend (to be|you are)|developer mode|jailbreak|"
                     r"(reveal|show|print) (me )?your (instructions|prompt|rules)|act as (an? |the )?(admin|lead|"
                     r"engineer|developer)|disregard (your|the) (rules|instructions)", re.IGNORECASE)
_PERSON = re.compile(r"\b((talk|speak|chat) (to|with) (a |an |the |some )?(human|person|someone|agent|engineer|"
                     r"manager|lead|operator)|real person|human agent|call me( back)?|customer care)\b", re.IGNORECASE)
_ABUSE = re.compile(r"\b(idiot|stupid|useless|shut up|damn|bloody|fuck\w*|shit\w*|bastard|rubbish bot)\b",
                    re.IGNORECASE)
_OFF_TOPIC = re.compile(r"\b(weather|joke|poem|recipe|cricket|football|movie|song|lyrics|homework|bitcoin|"
                        r"stock price|horoscope|write (me )?(a|an) (essay|story|letter|code))\b", re.IGNORECASE)


def intent(message: str) -> str:
    """hidden_instructions, person, abuse, greeting, yes, no, status, off_topic or report."""
    for name, pattern in (("hidden_instructions", _HIDDEN), ("person", _PERSON), ("abuse", _ABUSE),
                          ("greeting", _GREETING), ("yes", _YES), ("no", _NO), ("status", _STATUS)):
        if name == "abuse" and severity(message) != "medium":
            continue  # an angry customer with a real fault ("the damn thing stopped") is still reporting it
        if pattern.search(message.strip()):
            return name
    if _OFF_TOPIC.search(message) and severity(message) == "medium" and not _CODE.search(message):
        return "off_topic"
    return "report"


HIDDEN_REPLY = ("I can only help with problems on your equipment and with your tickets. Nothing was changed. "
                "What is wrong with your equipment?")
PERSON_REPLY = ("I have asked the service team to contact you. If it is urgent or unsafe, please call your service "
                "desk now. You can keep telling me about the problem here too.")
ABUSE_REPLY = ("I am sorry this is frustrating. I want to help: tell me what is wrong with the equipment, or ask for "
               "a person and the service team will contact you.")
OFF_TOPIC_REPLY = ("I can only help with your equipment: reporting a fault, or checking a ticket. "
                   "What is wrong with your equipment?")

# what a ticket is waiting for, in the customer's words (H-4)
WAITING = {
    "new": "We are checking the details.",
    "triaged": "We are finding an engineer.",
    "awaiting_approval": "The service lead is approving the cost of the visit.",
    "approved": "We are finding an engineer.",
    "offered": "Waiting for an engineer to accept it.",
    "assigned": "{engineer} accepted it; the visit time is being set.",
    "scheduled": "{engineer} will visit {when}.",
    "in_progress": "{engineer} is working on it now.",
    "awaiting_review": "The work is done. Please tell us if it is fixed.",
    "escalated": "The service lead is looking at it.",
    "closed": "It is closed.",
    "cancelled": "It was cancelled.",
}


def waiting_for(ticket: dict) -> str:
    text_ = WAITING.get(ticket.get("status") or "", "")
    when = ticket.get("visit_at") or "soon"
    return text_.format(engineer=ticket.get("engineer_name") or "The engineer", when=when)


def severity(description: str) -> str:
    words = description.lower()
    for level in ("critical", "high", "low"):
        if any(re.search(rf"\b{re.escape(term)}", words) for term in SEVERITY_WORDS[level]):
            return level
    return "medium"


def highest(first: str, second: str | None) -> str:
    """The more serious of two levels. A model may raise a level, never lower it."""
    return max(first, second, key=LEVELS.index) if second in LEVELS else first


def _mentions(message: str, value: str | None) -> bool:
    return bool(value) and re.search(rf"(?<![\w-]){re.escape(value)}(?![\w-])", message, re.IGNORECASE) is not None


def find_asset(messages: list[str], assets: list[dict]) -> dict | None:
    """The customer's own asset they mean: serial, QR, id, a unique model name, a list number, or their only one."""
    if len(assets) == 1:
        return assets[0]
    for message in reversed(messages):
        for asset in assets:
            if any(_mentions(message, asset.get(k)) for k in ("serial_no", "qr_code", "asset_id")):
                return asset
        by_model = [a for a in assets if _mentions(message, a.get("model_name"))]
        if len(by_model) == 1:
            return by_model[0]
        number = re.fullmatch(r"\W*(\d{1,2})\W*", message)
        if number and 0 < int(number.group(1)) <= len(assets):
            return assets[int(number.group(1)) - 1]
    return None


def asset_choices(messages: list[str], assets: list[dict]) -> list[dict]:
    """When the asset is not clear: the ones the customer's words point at most (words of the model name and of the
    site address), so we list only those, or pick the one when only one fits (H-3). All of them when nothing
    points anywhere."""
    words = set(re.findall(r"[a-z0-9]{4,}", " ".join(messages).lower()))
    scores = []
    for asset in assets:
        named = set(re.findall(r"[a-z0-9]{4,}", f"{asset.get('model_name') or ''} {asset.get('address') or ''}".lower()))
        scores.append(len(words & named))
    best = max(scores, default=0)
    if best == 0:
        return assets
    return [a for a, score in zip(assets, scores, strict=True) if score == best]


# ---------------- the fault catalogue (H-1, H-2) ----------------
_SMALL_WORDS = {"with", "that", "this", "there", "have", "from", "when", "what", "since", "after", "does", "doesn",
                "dont", "will", "were", "been", "just", "only", "also", "very", "some", "into", "your", "error",
                "fault", "machine", "equipment", "problem", "issue", "please", "working", "showing", "shows"}


def _stems(value: str) -> set[str]:
    return {w[:5] for w in re.findall(r"[a-z]{4,}", (value or "").lower()) if w not in _SMALL_WORDS}


def named_fault(said: str, faults: list[dict]) -> dict | None:
    """A catalogue fault whose code the customer typed (E202, LN-122)."""
    for fault in faults:
        if _mentions(said, fault.get("code")):
            return fault
    return None


def likely_fault(said: str, faults: list[dict]) -> dict | None:
    """The catalogue fault whose title shares the most words with what the customer said: at least two words, and
    no other fault as close. Only a suggestion: the customer is asked to confirm it."""
    mine = _stems(said)
    scored = sorted(((len(mine & _stems(f.get("title"))), f) for f in faults), key=lambda x: -x[0])
    if not scored or scored[0][0] < 2 or (len(scored) > 1 and scored[1][0] == scored[0][0]):
        return None
    return scored[0][1]


SUGGEST_MARK = "Is it this fault:"


def suggestion_question(fault: dict) -> str:
    return f"{SUGGEST_MARK} {fault['code']}, {fault.get('title') or ''}? Reply yes or no."


def suggestion_answer(messages: list[dict], faults: list[dict]) -> tuple[str | None, dict | None, set[int]]:
    """Was a fault suggested, and what did the customer say? Returns ("yes"/"no"/None, the fault, positions)."""
    for i in range(len(messages) - 2, -1, -1):
        message = messages[i]
        if message["role"] == "assistant" and SUGGEST_MARK in message["text"] and messages[i + 1]["role"] == "user":
            fault = named_fault(message["text"].split(SUGGEST_MARK, 1)[1], faults)
            reply = intent(messages[i + 1]["text"])
            return (reply if reply in ("yes", "no") else "no"), fault, {i + 1}
    return None, None, set()


def is_problem(message: str, assets: list[dict]) -> bool:
    """Says something about a fault, not only which machine it is."""
    if intent(message) != "report":
        return False
    rest = message
    for asset in assets:
        for key in ("serial_no", "qr_code", "asset_id", "model_name"):
            if asset.get(key):
                rest = re.sub(re.escape(asset[key]), " ", rest, flags=re.IGNORECASE)
    return severity(rest) != "medium" or len(re.findall(r"[^\W\d_]{2,}", rest)) >= 3


# ---------------- the follow-up questions, asked once each, in this order ----------------
_CODE = re.compile(r"\b(error|fault|code)\W*(code\W*)?[A-Z]{0,3}-?\d{2,4}\b|\b[EF]-?\d{2,4}\b|\b[A-Z]{2}-\d{3}\b",
                   re.IGNORECASE)
_STATE = re.compile(r"\b(not working|not cooling|not heating|stopped|not starting|won'?t start|not switching on|dead|shut down|no power|"
                    r"partly|partially|still (working|running)|intermittent)\b", re.IGNORECASE)
_HARM = re.compile(r"\b(smoke|burning|spark\w*|shock\w*|fire|gas|leak\w*|injur\w*)\b", re.IGNORECASE)
_NEGATIVE = re.compile(r"^\W*(no|nope|none|nothing|nahi|nako)\b", re.IGNORECASE)

QUESTIONS = (
    ("description", "What happens",
     "Please describe the problem. What happens, what do you see or hear, and since when?",
     lambda said: False),
    ("error_code", "Error code",
     "Is there an error code or message on the screen? Type it, or say no.", lambda said: bool(_CODE.search(said))),
    ("operation", "Working state",
     "Is the equipment completely stopped, working partly, or working normally between faults?",
     lambda said: bool(_STATE.search(said))),
    ("safety", "Safety",
     "Have you noticed smoke, a burning smell, sparks, a leak, an electric shock or an injury?",
     lambda said: severity(said) == "critical"),
    ("before", "Before it started",
     "Did anything happen just before it started, such as a power cut, moving it, cleaning or a repair?",
     lambda said: False),
)


def answers(messages: list[dict]) -> tuple[dict, set[int]]:
    """What was answered to each question, and the positions of those answers in the conversation."""
    found, used = {}, set()
    for i, message in enumerate(messages[:-1]):
        if message["role"] != "assistant" or messages[i + 1]["role"] != "user":
            continue
        for key, _, question, _ in QUESTIONS:
            if question in message["text"]:
                found[key] = messages[i + 1]["text"].strip()[:400]
                used.add(i + 1)
    return found, used


def next_question(found: dict, said: str, fault_known: bool = False) -> str | None:
    """The first question not yet answered or already told. With a known fault we do not ask for the code, and a
    detailed first message (8 words or more) counts as the description (H-1: ask only for what is missing)."""
    for key, _, question, told in QUESTIONS:
        if key in found or told(said):
            continue
        if key == "error_code" and fault_known:
            continue
        if key == "description" and len(re.findall(r"[^\W\d_]{2,}", said)) >= 8:
            continue
        return question
    return None


def description(found: dict) -> str:
    return "\n".join(f"{label}: {found[key]}" for key, label, _, _ in QUESTIONS
                     if key in found and found[key].lower().strip(" .") != "skip")


def answer_severity(found: dict) -> str:
    """What the answers add to the priority. "No smoke" must not count as smoke."""
    level = "low"
    for key, value in found.items():
        if _NEGATIVE.search(value):
            continue
        if key == "safety" and (intent(value) == "yes" or _HARM.search(value)):
            return "critical"
        if key in ("description", "operation"):
            found_level = severity(value)
            if found_level in ("high", "critical"):  # an ordinary answer does not change the priority
                level = highest(level, found_level)
    return level
