"""Vision port: read the text on a photo (an error screen or a product label).

The reading is UNTRUSTED: app/modules/agents/graphs/copilot/vision.py keeps only well-formed codes and a short model
name from it, whatever adapter made it. Adapters: `llm` (default: the chat model reads the picture), `azure` (Azure AI
Vision Image Analysis 4.0, Read), `fake` (tests).
"""
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class PhotoReading:
    error_codes: tuple[str, ...] = ()
    model: str | None = None
    visible_text: str = ""


class VisionPort(Protocol):
    def read(self, image: bytes, content_type: str) -> PhotoReading:
        """`image` has already been checked by content and stripped of its metadata (EXIF, GPS, comments)."""
        ...
