"""Guard port: content safety check on text going in or out."""
from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class GuardResult:
    allowed: bool
    reasons: list[str] = field(default_factory=list)


class GuardPort(Protocol):
    def check(self, text: str, *, direction: str = "input") -> GuardResult: ...

    def check_image(self, image: bytes) -> GuardResult:
        """A picture about to be stored: may it be kept. Same answer type as a text check."""
        ...

    def check_documents(self, texts: list[str]) -> list[bool]:
        """For each retrieved passage: may the assistant read it."""
        ...
