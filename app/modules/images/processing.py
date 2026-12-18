"""Turns uploaded bytes into a clean JPEG. Pure functions: no web, no database, no Blob.

Steps: sniff the type from the first bytes -> check the pixel count before decoding -> fully decode ->
apply the EXIF rotation -> flatten transparency onto white -> copy only the pixels into a NEW image ->
save as JPEG. The new image never gets the source's EXIF, GPS, XMP, ICC, comments or text chunks.
"""
import hashlib
import io
import warnings
from dataclasses import dataclass

from PIL import Image, ImageOps, UnidentifiedImageError

JPEG = "image/jpeg"
PNG = "image/png"

# content type -> (magic bytes at the start, formats Pillow may report for it)
SIGNATURES: dict[str, tuple[bytes, frozenset[str]]] = {
    JPEG: (b"\xff\xd8\xff", frozenset({"JPEG", "MPO"})),  # MPO = JPEG with extra frames, from some cameras
    PNG: (b"\x89PNG\r\n\x1a\n", frozenset({"PNG"})),
}
SNIFF_BYTES = 8
WHITE = (255, 255, 255)


class ImageRejected(ValueError):
    """The upload is not an image we accept. `status` is the HTTP status to answer with."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


@dataclass(frozen=True)
class CleanImage:
    data: bytes
    width: int
    height: int
    sha256: str
    original_content_type: str
    content_type: str = JPEG


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sniff(head: bytes) -> str | None:
    """Content type from the first bytes, or None. The filename and the client's Content-Type are never used."""
    for content_type, (magic, _) in SIGNATURES.items():
        if head.startswith(magic):
            return content_type
    return None


def _open_checked(data: bytes, content_type: str, max_pixels: int) -> Image.Image:
    """Open, check format and size, then fully decode. Every failure becomes ImageRejected."""
    allowed_formats = SIGNATURES[content_type][1]
    try:
        with warnings.catch_warnings():
            # Pillow warns (then errors) on huge images; treat its warning as a refusal too.
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as probe:  # reads the header only
                if probe.format not in allowed_formats:
                    raise ImageRejected(415, "File content does not match a JPEG or PNG image")
                width, height = probe.size
                if width < 1 or height < 1:
                    raise ImageRejected(422, "Image has no pixels")
                if width * height > max_pixels:
                    raise ImageRejected(422, f"Image is too large: {width}x{height} pixels (limit {max_pixels})")
                probe.verify()  # structure and checksums (PNG CRCs); the object is unusable afterwards
            image = Image.open(io.BytesIO(data))
            image.load()  # full decode; truncated or corrupt data raises here
            return image
    except ImageRejected:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise ImageRejected(422, "Image has too many pixels") from exc
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, EOFError) as exc:
        raise ImageRejected(422, "Image is corrupt or cannot be decoded") from exc


def _flatten(image: Image.Image) -> Image.Image:
    """RGB with transparent pixels painted on white."""
    if image.mode == "P":
        image = image.convert("RGBA" if "transparency" in image.info else "RGB")
    if image.mode in ("RGBA", "LA", "PA") or (image.mode in ("RGB", "L") and "transparency" in image.info):
        rgba = image.convert("RGBA")
        background = Image.new("RGB", rgba.size, WHITE)
        background.paste(rgba, mask=rgba.getchannel("A"))
        return background
    return image.convert("RGB")


def to_clean_jpeg(data: bytes, *, max_pixels: int, quality: int) -> CleanImage:
    """The whole pipeline. Raises ImageRejected for anything we will not store."""
    if not data:
        raise ImageRejected(422, "File is empty")
    content_type = sniff(data[:SNIFF_BYTES])
    if content_type is None:
        raise ImageRejected(415, "Only JPEG and PNG images are accepted (checked by file content)")
    image = _open_checked(data, content_type, max_pixels)
    try:
        upright = ImageOps.exif_transpose(image)  # turn it the way the camera meant, before EXIF is dropped
        rgb = _flatten(upright)
        clean = Image.new("RGB", rgb.size)  # a fresh image: pixels only, empty .info
        clean.paste(rgb)
        out = io.BytesIO()
        clean.save(out, format="JPEG", quality=quality, optimize=True)
    except (OSError, ValueError) as exc:
        raise ImageRejected(422, "Image could not be converted") from exc
    finally:
        image.close()
    jpeg = out.getvalue()
    return CleanImage(data=jpeg, width=clean.width, height=clean.height, sha256=sha256_hex(jpeg),
                      original_content_type=content_type)