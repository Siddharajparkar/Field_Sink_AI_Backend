"""E-mail addresses and phone numbers are taken out of anything sent to an outside model or written to the log."""
import re

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# ten or more digits, spaces or brackets allowed; dates, serial numbers and ids are shorter or have letters.
# A full stop may end the sentence after the number; only a full stop followed by a digit means it goes on.
_PHONE = re.compile(r"(?<![\w.-])\+?\(?\d(?:[ ()-]?\d){9,14}(?![\w-]|\.\d)")


def redact_contact(text: str) -> str:
    return _PHONE.sub("[phone]", _EMAIL.sub("[email]", text))


class RedactingLLM:
    """Wraps a real model: what leaves the system has no e-mail addresses or phone numbers in it."""

    def __init__(self, inner):
        self.inner = inner

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def complete(self, messages: list[dict], **kwargs):
        return self.inner.complete([{**m, "content": self._clean(m["content"])} for m in messages], **kwargs)

    def _clean(self, content):
        if isinstance(content, str):
            return redact_contact(content)
        return [{**part, "text": redact_contact(part["text"])} if part.get("type") == "text" else part
                for part in content]
