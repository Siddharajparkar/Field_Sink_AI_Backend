"""Image makers for the images tests. Everything is built in memory; no binary files in the repo."""
import io

from PIL import Image

GPS_IFD = 0x8825
ORIENTATION = 0x0112
MAKE = 0x010F


def exif_with_gps(orientation: int | None = None) -> Image.Exif:
    exif = Image.Exif()
    exif[MAKE] = "SecretCam"
    exif[0x0132] = "2026:12:01 10:00:00"  # DateTime
    if orientation:
        exif[ORIENTATION] = orientation
    exif.get_ifd(GPS_IFD).update({1: "N", 2: (12.0, 58.0, 0.0), 3: "E", 4: (77.0, 35.0, 0.0)})
    return exif


def jpeg_bytes(size=(64, 32), color=(10, 120, 200), exif: Image.Exif | None = None, comment: bytes | None = None,
               xmp: bytes | None = None) -> bytes:
    out = io.BytesIO()
    kw = {}
    if exif is not None:
        kw["exif"] = exif.tobytes()
    if comment:
        kw["comment"] = comment
    if xmp:
        kw["xmp"] = xmp
    Image.new("RGB", size, color).save(out, format="JPEG", quality=95, **kw)
    return out.getvalue()


def png_bytes(size=(40, 20), mode="RGB", color=(0, 200, 0), text: dict | None = None) -> bytes:
    from PIL import PngImagePlugin

    out = io.BytesIO()
    info = None
    if text:
        info = PngImagePlugin.PngInfo()
        for k, v in text.items():
            info.add_text(k, v)
    Image.new(mode, size, color).save(out, format="PNG", pnginfo=info)
    return out.getvalue()


def transparent_png(size=(10, 10)) -> bytes:
    """Left half fully transparent (red underneath), right half opaque blue."""
    image = Image.new("RGBA", size, (255, 0, 0, 0))
    for x in range(size[0] // 2, size[0]):
        for y in range(size[1]):
            image.putpixel((x, y), (0, 0, 255, 255))
    out = io.BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


def open_image(data: bytes) -> Image.Image:
    image = Image.open(io.BytesIO(data))
    image.load()
    return image