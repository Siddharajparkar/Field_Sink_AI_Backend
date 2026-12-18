"""Which tickets a named person must look at (tasks 694, 626). The rules are data: config `policy.rules`.

A rule is {"category": "safety", "words": ["gas leak", ...]}. Money is handled by the approval limit, not here.
"""
import re

from app.core.deps import get_config_service


def matched(said: str) -> tuple[str, str] | None:
    """(category, the words that matched) of the first rule the text meets, else None."""
    for rule in get_config_service().get("policy.rules") or []:
        for words in rule.get("words") or []:
            if re.search(rf"(?<!\w){re.escape(words)}(?!\w)", said, re.IGNORECASE):
                return rule.get("category", "policy"), words
    return None
