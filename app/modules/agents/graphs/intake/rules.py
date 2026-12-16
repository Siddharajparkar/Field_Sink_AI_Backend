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
