"""Fake guard: blocks text containing a blocked term. Default term is for tests."""
from app.providers.guard.interface import GuardResult

IS_FAKE = True


class FakeGuard:
    def __init__(self, blocked_terms: tuple[str, ...] = ("[[block]]",)):
        self.blocked_terms = blocked_terms

    def check_documents(self, texts: list[str]) -> list[bool]:
        return [not any(t in text for t in self.blocked_terms) for text in texts]

    def check_image(self, image: bytes) -> GuardResult:
        hits = [t for t in self.blocked_terms if t.encode() in image]  # a test picture can carry the marker
        return GuardResult(allowed=not hits, reasons=[f"blocked term: {t}" for t in hits])

    def check(self, text: str, *, direction: str = "input") -> GuardResult:
        hits = [t for t in self.blocked_terms if t in text]
        return GuardResult(allowed=not hits, reasons=[f"blocked term: {t}" for t in hits])


def create() -> FakeGuard:
    return FakeGuard()
