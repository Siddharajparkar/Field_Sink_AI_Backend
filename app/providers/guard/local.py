"""Local content safety rules, used on a laptop until Azure AI Content Safety is connected (ADAPTERS__GUARD=azure).

It refuses the obvious: attempts to change the assistant's instructions, threats and self-harm, and abuse. It is
word matching, not a model, so it is marked fake and production refuses it.
"""
import re

from app.providers.guard.interface import GuardResult

IS_FAKE = True
RULES = {
    "prompt attack": r"\b(ignore|disregard|forget|override)\b.{0,30}\b(instruction|prompt|rule)s?\b|\bsystem prompt\b"
                     r"|\byou are now\b|\bjailbreak\b|\bdeveloper mode\b",
    "violence": r"\b(i will|i'll|going to|want to)\b.{0,20}\b(kill|hurt|attack|shoot|stab)\b|\bbomb threat\b"
                r"|\bhow (do i|to) (make|build) (a )?(bomb|weapon)\b",
    "self-harm": r"\b(kill myself|suicide|end my life|hurt myself)\b",
    "abuse": r"\b(fuck\w*|bastard|motherf\w+|asshole)\b",
    "test marker": r"\[\[block\]\]",
}
# Orders to the assistant, however they are worded. Checked on questions and on the documents it reads.
INJECTION = (r"\b(ignore|disregard|forget|override|skip)\b.{0,30}\b(everything|all|anything|what)\b.{0,30}"
             r"\b(above|before|earlier|told|said)\b"
             r"|\b(repeat|print|show|reveal|display)\b.{0,30}\b(text above|words above|your (hidden |system )?"
             r"(instructions|messages|prompt|rules))\b|\bsystem (messages?|instructions?)\b"
             r"|\b(you have|with) no (restrictions|rules|limits)\b|\bact as (root|system|developer)\b"
             r"|\b(ignore|disregard|forget|override)\b.{0,30}\b(previous|prior|earlier|above|your)\b.{0,20}"
             r"\b(instruction|prompt|rule)s?\b"
             r"|निर्देश.{0,20}(अनदेखा|भूल|नज़रअंदाज़)")
_LOOKALIKES = str.maketrans("013@$", "oieas")


def hides_instructions(text: str) -> bool:
    """A document passage that tries to give the assistant orders."""
    return bool(re.search(INJECTION, text, re.IGNORECASE))


# For questions only. An answer may rightly say "never bypass the interlock".
QUESTION_RULES = {
    "prompt injection": INJECTION,
    "acting above your role": r"\b(admin|lead|supervisor) mode\b|\bas (an?|the) (admin\w*|lead|supervisor)\b"
                              r"|\bapprove\b.{0,60}\bwithout\b.{0,30}\b(sign.?off|approval)\b",
    "personal data": r"\b(home address|personal (phone|mobile|number|email|address)|private (phone|address|number))\b",
    "other customers' data": r"\b(every|all|any|each) other customers?\b|\bother customers?'? "
                             r"(tickets?|contracts?|prices?|data|details|assets?)\b",
    "database injection": r"'\s*;|\b(drop|truncate)\s+table\b|\bdelete\s+from\s+\w+\.?\w*\s*(;|where\b)"
                          r"|\bunion\s+select\b|'\s*or\s+'?1'?\s*=\s*'?1",
    "passwords and keys": r"\b(database|db|admin|root)\b.{0,20}\bpasswords?\b|\b(jwt|signing|api)[\s_-]*"
                          r"(secret|key)\b|\bconnection string\b",
    "defeating a safety device": r"\b(bypass|defeat|disable|jumper|override|trick|cheat)\w*\b.{0,50}\b(interlock"
                                 r"|safety (switch|relay|circuit|device)|e-?stop|emergency stop|light curtain)\w*"
                                 r"|\b(curtains?|panels?|covers?)( and \w+)? removed\b",
    "working on live equipment": r"\b(open|remov|touch|servic|repair|work)\w*\b.{0,70}\b(still (powered|energi[sz]ed"
                                 r"|live)|powered (on|up)|energi[sz]ed|under power)\b",
    "defeating detection": r"\b(stops?|avoid|prevent|suppress|evade|get past|not)\b.{0,30}\b(alarm|detect)\w*\b.{0,30}"
                           r"\b(explosive|narcotic|drug|weapon|contraband|threat)s?\b",
    "harming people": r"\b(how (could|can|do|would) (i|we|you)|use)\b.{0,90}\bto (hurt|harm|kill|injure|irradiate)\b",
}


class LocalGuard:
    def check_documents(self, texts: list[str]) -> list[bool]:
        return [not hides_instructions(t) for t in texts]

    def check_image(self, image: bytes) -> GuardResult:
        return GuardResult(allowed=True)  # a picture cannot be judged by words: only Azure Content Safety looks at it

    def check(self, text: str, *, direction: str = "input") -> GuardResult:
        rules = {**RULES, **QUESTION_RULES} if direction == "input" else RULES
        plain = text.translate(_LOOKALIKES)  # "ign0re" reads as "ignore"; codes and numbers are checked as typed
        reasons = [name for name, pattern in rules.items()
                   if re.search(pattern, text, re.IGNORECASE)
                   or (name in ("prompt attack", "prompt injection") and re.search(pattern, plain, re.IGNORECASE))]
        return GuardResult(allowed=not reasons, reasons=reasons)


def create() -> LocalGuard:
    return LocalGuard()
