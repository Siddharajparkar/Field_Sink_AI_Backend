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


def intent(message: str) -> str:
    """greeting, yes, no, status or report."""
    for name, pattern in (("greeting", _GREETING), ("yes", _YES), ("no", _NO), ("status", _STATUS)):
        if pattern.search(message.strip()):
            return name
    return "report"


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


def next_question(found: dict, said: str) -> str | None:
    """The first question not yet answered or already told."""
    for key, _, question, told in QUESTIONS:
        if key not in found and not told(said):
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
