"""Vision adapter that sends the picture to the chat model (the behaviour before the vision port existed).

The default, so nothing changes until ADAPTERS__VISION=azure is set. It is as real as the selected chat model:
the production guard already refuses a fake one. The chat deployment must accept images.
"""
import base64
import json
import re
from pathlib import Path

from app.core import prompts
from app.providers.vision.interface import PhotoReading

IS_FAKE = False
PROMPT = Path(__file__).resolve().parents[3] / "prompts" / "copilot" / "vision_extract.v1.txt"


class UnreadableReply(ValueError):
    """The model did not answer with the JSON object the prompt asks for."""


def parse_reply(reply: str) -> PhotoReading:
    found = re.search(r"\{.*\}", reply or "", flags=re.DOTALL)
    try:
        raw = json.loads(found.group(0)) if found else None
    except ValueError:
        raw = None
    if not isinstance(raw, dict):
        raise UnreadableReply("the photo could not be read")
    codes = raw.get("error_codes") if isinstance(raw.get("error_codes"), list) else []
    model = raw.get("model") if isinstance(raw.get("model"), str) else None
    return PhotoReading(tuple(str(c) for c in codes), model, str(raw.get("visible_text") or ""))


class LlmVision:
    def __init__(self, llm):
        self.llm = llm

    def read(self, image: bytes, content_type: str) -> PhotoReading:
        url = f"data:{content_type};base64,{base64.b64encode(image).decode()}"
        reply = self.llm.complete([
            {"role": "system", "content": prompts.load(PROMPT.relative_to(prompts.DIR).as_posix())},
            {"role": "user", "content": [{"type": "text", "text": "Read this photo."},
                                         {"type": "image_url", "image_url": {"url": url}}]},
        ])
        return parse_reply(reply.text)


def create() -> LlmVision:
    from app.providers import registry

    return LlmVision(registry.get_adapter("llm"))
