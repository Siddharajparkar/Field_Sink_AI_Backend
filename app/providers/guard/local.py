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


class LocalGuard:
    def check(self, text: str, *, direction: str = "input") -> GuardResult:
        reasons = [name for name, pattern in RULES.items() if re.search(pattern, text, re.IGNORECASE)]
        return GuardResult(allowed=not reasons, reasons=reasons)


def create() -> LocalGuard:
    return LocalGuard()
