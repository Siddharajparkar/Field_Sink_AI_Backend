"""Remove personal data from text before it is stored as knowledge (task 561). Plain rules, no model.

Removes e-mail addresses, phone numbers, addresses of web pages, titled names (Mr. X) and every name the caller
passes in (the customer, the contacts, the engineers and the users known to the database). A name the database does
not know and that has no title cannot be recognised: that limit is logged in team/DECISIONS.md.
"""
import re

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_URL = re.compile(r"\bhttps?://\S+")
# 8 or more digits, optionally with + ( ) - . and spaces between them
_PHONE = re.compile(r"(?<![\w-])\+?\(?\d(?:[ ().-]?\d){7,14}(?![\w-])")
_TITLED = re.compile(r"\b(?:Mr|Mrs|Ms|Miss|Dr|Shri|Smt)\.?\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?")


def redact(text: str, names: list[str] | tuple[str, ...] = ()) -> str:
    out = _URL.sub("[link]", text or "")
    out = _EMAIL.sub("[email]", out)
    out = _PHONE.sub("[phone]", out)
    out = _TITLED.sub("[name]", out)
    words = set()
    for name in names:
        name = (name or "").strip()
        if len(name) < 3:
            continue
        words.add(name)
        words.update(part for part in name.split() if len(part) >= 3 and part[0].isupper())
    for word in sorted(words, key=len, reverse=True):  # full names first
        out = re.sub(rf"\b{re.escape(word)}\b", "[name]", out, flags=re.IGNORECASE)
    return out


def has_personal_data(text: str, names: list[str] | tuple[str, ...] = ()) -> bool:
    return redact(text, names) != (text or "")
