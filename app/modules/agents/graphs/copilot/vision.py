"""vision_extract (task 182, M1): read the error code and model from a photo the engineer attached.

Order: check the ids, load the bytes, check the type BY CONTENT and the size, remove the metadata (EXIF, GPS,
comments), hash, and only then send the picture to the model. The model's reply is untrusted: only well-formed codes
and a short model name are kept.

Attachments: there is no attachments table yet (task 401, images module). Until then the photo is read from the
private Blob at `tickets/<ticket_id>/<upload_id>`, so a photo of another ticket can never be named. The caller checks
that the engineer may see the ticket (task 185).
"""
import base64
import hashlib
import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from app.core import prompts
from app.providers.llm.interface import LLMPort

PROMPT = Path(__file__).resolve().parents[5] / "prompts" / "copilot" / "vision_extract.v1.txt"
DEFAULT_MAX_MB = 10  # used while config key images.max_upload_mb has no value (M5's key)
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
_CODE = re.compile(r"^(?=.*\d)[A-Z0-9][A-Z0-9-]{1,15}$")
_PNG = b"\x89PNG\r\n\x1a\n"
_PNG_DROP = (b"eXIf", b"tEXt", b"zTXt", b"iTXt", b"tIME")
_JPEG_DROP = (0xE1, 0xED, 0xFE)  # EXIF and XMP, IPTC, comment


class PhotoError(ValueError):
    pass


@dataclass(frozen=True)
class PhotoFacts:
    error_codes: tuple[str, ...]
    model: str | None
    visible_text: str
    sha256: str  # of the file as stored


def sniff(data: bytes) -> str:
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(_PNG):
        return "image/png"
    raise PhotoError("only JPEG and PNG photos can be read")


def _strip_jpeg(data: bytes) -> bytes:
    out, i = bytearray(data[:2]), 2
    while i + 4 <= len(data):
        if data[i] != 0xFF:
            break
        marker = data[i + 1]
        if marker == 0xFF:  # fill byte
            i += 1
            continue
        length = int.from_bytes(data[i + 2:i + 4], "big")
        if length < 2 or i + 2 + length > len(data):
            break
        if marker == 0xDA:  # start of scan: the picture itself, up to the end marker (anything after it is dropped)
            end = data.find(b"\xff\xd9", i + 2 + length)
            if end < 0:
                break
            return bytes(out + data[i:end + 2])
        if marker not in _JPEG_DROP:
            out += data[i:i + 2 + length]
        i += 2 + length
    raise PhotoError("the photo file is damaged")


def _strip_png(data: bytes) -> bytes:
    out, i = bytearray(_PNG), len(_PNG)
    while i + 12 <= len(data):
        length = int.from_bytes(data[i:i + 4], "big")
        kind, end = data[i + 4:i + 8], i + 12 + length
        if end > len(data):
            break
        if kind not in _PNG_DROP:
            out += data[i:end]
        if kind == b"IEND":
            return bytes(out)
        i = end
    raise PhotoError("the photo file is damaged")


def strip_metadata(data: bytes) -> tuple[bytes, str]:
    content_type = sniff(data)
    return (_strip_jpeg(data) if content_type == "image/jpeg" else _strip_png(data)), content_type


def blob_loader(blob) -> Callable[[str, str], bytes]:
    def load(ticket_id: str, upload_id: str) -> bytes:
        return blob.get(f"tickets/{ticket_id}/{upload_id}")
    return load


def parse_facts(reply: str) -> tuple[tuple[str, ...], str | None, str]:
    found = re.search(r"\{.*\}", reply or "", flags=re.DOTALL)
    try:
        raw = json.loads(found.group(0)) if found else None
    except ValueError:
        raw = None
    if not isinstance(raw, dict):
        raise PhotoError("the photo could not be read")
    codes = raw.get("error_codes") if isinstance(raw.get("error_codes"), list) else []
    codes = tuple(dict.fromkeys(c for c in (str(x).strip().upper() for x in codes) if _CODE.match(c)))[:5]
    model = raw.get("model")
    model = re.sub(r"[^\w .-]", "", model).strip()[:40] if isinstance(model, str) else None
    return codes, model or None, str(raw.get("visible_text") or "")[:500]


def extract(llm: LLMPort, load: Callable[[str, str], bytes], ticket_id: str | None, upload_id: str,
            max_mb: int | None = None) -> PhotoFacts:
    if not ticket_id or not _ID.match(ticket_id) or not _ID.match(upload_id or ""):
        raise PhotoError("a photo needs a valid ticket and upload id")
    try:
        data = load(ticket_id, upload_id)
    except KeyError as exc:
        raise PhotoError("the photo was not found for this ticket") from exc
    if len(data) > (max_mb or DEFAULT_MAX_MB) * 1024 * 1024:
        raise PhotoError("the photo is too large")
    clean, content_type = strip_metadata(data)
    url = f"data:{content_type};base64,{base64.b64encode(clean).decode()}"
    reply = llm.complete([
        {"role": "system", "content": prompts.load(PROMPT.relative_to(prompts.DIR).as_posix())},
        {"role": "user", "content": [{"type": "text", "text": "Read this photo."},
                                     {"type": "image_url", "image_url": {"url": url}}]},
    ])
    codes, model, visible = parse_facts(reply.text)
    return PhotoFacts(codes, model, visible, hashlib.sha256(data).hexdigest())
