"""Azure AI Vision adapter for the vision port (Image Analysis 4.0, the Read feature), over plain HTTPS.

No extra package: httpx is already a runtime dependency. Select it with ADAPTERS__VISION=azure. Environment variables
(names only): AZURE_VISION_ENDPOINT, AZURE_VISION_KEY. Optional: AZURE_VISION_TIMEOUT_SECONDS (default 10), AZURE_VISION_RETRIES (default 2),
AZURE_VISION_CAPTION=1 to also ask for a one-line caption (only some regions offer captions).

Image Analysis is not offered in any India region: the resource lives in another region (for example Southeast Asia),
so photos leave India. The photo sent has no metadata (vision.py strips EXIF and GPS first).

The service returns lines of text, not codes. A word counts as an error code when it has the shape of one (E202,
ERR-105, F12) and either its line names an error (error, fault, alarm, code) or it starts with E, ERR or F. The
catalogue check in the Copilot then flags any code the machine does not have. A model is read only after a "Model"
label. Nothing is guessed: a photo with no such text gives no code.
"""
import os
import re
import time

import httpx

from app.providers.vision.interface import PhotoReading

IS_FAKE = False
API_VERSION = "2024-02-01"
DEFAULT_TIMEOUT_SECONDS = 10.0
DEFAULT_RETRIES = 2  # 429 and 5xx are asked again after the wait the service names
MAX_WAIT_SECONDS = 3.0
MIN_TAG_CONFIDENCE = 0.6
MAX_BYTES = 20 * 1024 * 1024  # the service refuses larger images
_SHAPE = re.compile(r"^[A-Z]{1,4}-?\d{1,5}[A-Z]?$")
_ERROR_WORDS = re.compile(r"\b(error|err|fault|alarm|code|warning|fail(?:ure|ed)?)\b", re.IGNORECASE)
_CODE_START = re.compile(r"^(E|ERR|F)-?\d")
_MODEL = re.compile(r"\bmodel(?:\s*(?:no|number))?\.?\s*[:#-]?\s*([A-Za-z0-9][\w .-]{1,39})", re.IGNORECASE)


class VisionUnavailable(RuntimeError):
    """The service could not be reached or answered badly; the Copilot says the photo could not be read now."""


def codes_and_model(lines: list[str]) -> tuple[tuple[str, ...], str | None]:
    codes: list[str] = []
    model = None
    for line in lines:
        if model is None and (found := _MODEL.search(line)):
            model = found.group(1).strip()
            continue  # a model line holds no error code
        error_line = bool(_ERROR_WORDS.search(line))
        for word in re.split(r"[\s:;,()\[\]/]+", line.upper()):
            word = word.strip(".")
            if _SHAPE.match(word) and (error_line or _CODE_START.match(word)):
                codes.append(word)
    return tuple(dict.fromkeys(codes)), model


class AzureVision:
    def __init__(self, client: httpx.Client, endpoint: str, key: str, caption: bool = False,
                 retries: int = DEFAULT_RETRIES):
        self.client = client
        self.retries = retries
        self.endpoint = endpoint.rstrip("/")
        self.key = key
        self.caption = caption

    def read(self, image: bytes, content_type: str) -> PhotoReading:
        if len(image) > MAX_BYTES:
            raise ValueError("the photo is too large for Azure AI Vision")
        features = "read,tags,caption" if self.caption else "read,tags"
        try:
            body = self._analyse(image, features)
        except (httpx.HTTPError, ValueError) as exc:
            raise VisionUnavailable(f"Azure AI Vision: {type(exc).__name__}") from exc
        lines = [str(line.get("text", "")) for block in (body.get("readResult") or {}).get("blocks", [])
                 for line in block.get("lines", [])]
        codes, model = codes_and_model(lines)
        caption = ((body.get("captionResult") or {}).get("text") or "").strip()
        visible = " ".join([caption, *lines]).strip() if caption else " ".join(lines)
        tags = tuple(str(t.get("name")) for t in (body.get("tagsResult") or {}).get("values", [])
                     if t.get("name") and float(t.get("confidence") or 0) >= MIN_TAG_CONFIDENCE)[:12]
        return PhotoReading(codes, model, visible, caption, tags)

    def _analyse(self, image: bytes, features: str) -> dict:
        for attempt in range(self.retries + 1):
            resp = self.client.post(f"{self.endpoint}/computervision/imageanalysis:analyze",
                                    params={"api-version": API_VERSION, "features": features, "language": "en"},
                                    headers={"Ocp-Apim-Subscription-Key": self.key,
                                             "Content-Type": "application/octet-stream"},
                                    content=image)
            if (resp.status_code == 429 or resp.status_code >= 500) and attempt < self.retries:
                try:
                    wait = float(resp.headers.get("retry-after") or 1)
                except ValueError:
                    wait = 1.0
                time.sleep(min(max(wait, 0.2), MAX_WAIT_SECONDS))
                continue
            resp.raise_for_status()
            return resp.json()
        raise httpx.HTTPError("unreachable")  # the loop always returns or raises above


def create() -> AzureVision:
    endpoint, key = os.environ.get("AZURE_VISION_ENDPOINT"), os.environ.get("AZURE_VISION_KEY")
    if not endpoint or not key:
        raise RuntimeError("Set AZURE_VISION_ENDPOINT and AZURE_VISION_KEY.")
    timeout = float(os.environ.get("AZURE_VISION_TIMEOUT_SECONDS") or DEFAULT_TIMEOUT_SECONDS)
    retries = int(os.environ.get("AZURE_VISION_RETRIES") or DEFAULT_RETRIES)
    return AzureVision(httpx.Client(timeout=timeout), endpoint, key, os.environ.get("AZURE_VISION_CAPTION") == "1", retries)
