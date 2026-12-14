"""FSA-401: the clean-JPEG pipeline (no web, no database)."""
import hashlib
import io

import pytest
from PIL import Image

from app.modules.images.processing import ImageRejected, sniff, to_clean_jpeg
from tests.images.helpers import (
    GPS_IFD,
    ORIENTATION,
    exif_with_gps,
    jpeg_bytes,
    open_image,
    png_bytes,
    transparent_png,
)

LIMITS = {"max_pixels": 40_000_000, "quality": 90}


def test_sniff_reads_magic_bytes_only():
    assert sniff(b"\xff\xd8\xff\xe0rest") == "image/jpeg"
    assert sniff(b"\x89PNG\r\n\x1a\nrest") == "image/png"
    assert sniff(b"GIF89a") is None
    assert sniff(b"MZ\x90\x00") is None  # a Windows .exe


def test_png_becomes_a_decodable_jpeg():
    out = to_clean_jpeg(png_bytes(), **LIMITS)
    assert out.data.startswith(b"\xff\xd8\xff") and out.content_type == "image/jpeg"
    assert out.original_content_type == "image/png"
    image = open_image(out.data)
    assert image.format == "JPEG" and image.mode == "RGB" and image.size == (40, 20)


def test_jpeg_is_re_encoded_not_copied():
    original = jpeg_bytes()
    out = to_clean_jpeg(original, **LIMITS)
    assert out.data != original and open_image(out.data).format == "JPEG"
    assert out.original_content_type == "image/jpeg"


def test_exif_gps_xmp_and_comments_are_gone():
    original = jpeg_bytes(exif=exif_with_gps(), comment=b"shot at customer site", xmp=b"<x:xmpmeta>secret</x:xmpmeta>")
    assert b"SecretCam" in original and b"secret" in original  # the test input really carries them
    out = to_clean_jpeg(original, **LIMITS)
    image = open_image(out.data)
    assert not image.getexif() and not image.getexif().get_ifd(GPS_IFD)
    for key in ("exif", "xmp", "comment", "icc_profile", "XML:com.adobe.xmp"):
        assert key not in image.info, key
    assert b"SecretCam" not in out.data and b"secret" not in out.data and b"Exif" not in out.data


def test_png_text_chunks_are_gone():
    out = to_clean_jpeg(png_bytes(text={"Author": "Field Engineer 7", "GPS": "12.9,77.5"}), **LIMITS)
    assert b"Field Engineer 7" not in out.data and b"12.9,77.5" not in out.data


def test_exif_orientation_is_applied_before_stripping():
    # stored 64x32 landscape, EXIF says "rotate 90 CW" (orientation 6): the viewer expects 32x64 portrait
    out = to_clean_jpeg(jpeg_bytes(size=(64, 32), exif=exif_with_gps(orientation=6)), **LIMITS)
    image = open_image(out.data)
    assert image.size == (32, 64) and (out.width, out.height) == (32, 64)
    assert ORIENTATION not in image.getexif()


def test_transparent_png_goes_on_white():
    image = open_image(to_clean_jpeg(transparent_png(), **LIMITS).data)
    r, g, b = image.getpixel((1, 5))  # was transparent
    assert min(r, g, b) > 240, (r, g, b)
    r, g, b = image.getpixel((8, 5))  # was opaque blue
    assert b > 200 and r < 60


@pytest.mark.parametrize("mode,color", [("L", 128), ("LA", (128, 0)), ("P", 3), ("I;16", 1000), ("CMYK", (0, 0, 0, 0))])
def test_other_modes_end_as_rgb(mode, color):
    out = io.BytesIO()
    fmt = "JPEG" if mode == "CMYK" else "PNG"
    Image.new(mode, (8, 8), color).save(out, format=fmt)
    assert open_image(to_clean_jpeg(out.getvalue(), **LIMITS).data).mode == "RGB"


def test_hash_is_sha256_of_the_stored_bytes():
    out = to_clean_jpeg(png_bytes(), **LIMITS)
    assert out.sha256 == hashlib.sha256(out.data).hexdigest()


def test_quality_setting_is_used():
    noisy = Image.effect_noise((256, 256), 80).convert("RGB")
    buf = io.BytesIO()
    noisy.save(buf, format="PNG")
    low = to_clean_jpeg(buf.getvalue(), max_pixels=40_000_000, quality=50)
    high = to_clean_jpeg(buf.getvalue(), max_pixels=40_000_000, quality=95)
    assert len(low.data) < len(high.data)


@pytest.mark.parametrize("data,status", [
    (b"", 422),                                             # empty
    (b"MZ\x90\x00" + b"\x00" * 100, 415),                   # .exe renamed to .png
    (b"GIF89a" + b"\x00" * 100, 415),                       # real format we do not accept
    (b"%PDF-1.7\n", 415),
    (b"\x89PNG\r\n\x1a\n" + b"garbage" * 20, 422),          # right magic, broken body
    (b"\xff\xd8\xff\xe0" + b"\x00" * 50, 422),
])
def test_bad_files_are_refused(data, status):
    with pytest.raises(ImageRejected) as err:
        to_clean_jpeg(data, **LIMITS)
    assert err.value.status == status


def test_truncated_jpeg_is_refused():
    data = jpeg_bytes(size=(256, 256))
    with pytest.raises(ImageRejected) as err:
        to_clean_jpeg(data[: len(data) // 2], **LIMITS)
    assert err.value.status == 422


def test_too_many_pixels_is_refused_before_decoding():
    big = png_bytes(size=(3000, 2000))  # 6 MP, but tiny on disk (one colour)
    with pytest.raises(ImageRejected) as err:
        to_clean_jpeg(big, max_pixels=5_000_000, quality=90)
    assert err.value.status == 422 and "pixels" in err.value.message
    assert to_clean_jpeg(big, max_pixels=6_000_000, quality=90).width == 3000