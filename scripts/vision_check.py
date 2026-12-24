"""Try the real Azure AI Vision and Content Safety image services with three sample pictures. Prints results only.

    uv run python -m scripts.vision_check

Needs `az login`. The endpoints and keys are read from Key Vault (KEY_VAULT_NAME in .env, default the project vault)
into this process only; a value already in the environment wins. Nothing is written to disk and no secret is printed.
The pictures are drawn here: an error screen, a name plate, and a blank wall.
"""
import io
import os
import sys
import time

from PIL import Image, ImageDraw, ImageFont

from scripts import localdb
from scripts.server import vault_reader

SECRETS = {"AZURE_VISION_ENDPOINT": "azure-vision-endpoint", "AZURE_VISION_KEY": "azure-vision-key",
           "AZURE_CONTENT_SAFETY_ENDPOINT": "azure-content-safety-endpoint",
           "AZURE_CONTENT_SAFETY_KEY": "azure-content-safety-key"}


def picture(*lines: str, dark: bool = True) -> bytes:
    image = Image.new("RGB", (900, 500), (15, 25, 15) if dark else (235, 235, 230))
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=54)
    for n, line in enumerate(lines):
        draw.text((40, 60 + n * 110), line, fill=(120, 255, 120) if dark else (30, 30, 30), font=font)
    out = io.BytesIO()
    image.save(out, "JPEG", quality=92)
    return out.getvalue()


def main() -> int:
    from azure.identity import AzureCliCredential

    localdb.load_env_file()
    vault = os.environ.get("KEY_VAULT_NAME") or "kv-fsai-g2-sch-sin-01"
    get = vault_reader(vault, credential=AzureCliCredential())
    for name, secret in SECRETS.items():
        if not os.environ.get(name):
            os.environ[name] = get(secret)
    from app.providers.guard import azure as guard
    from app.providers.vision import azure as vision

    reader, safety = vision.create(), guard.create()
    reader.caption = os.environ.get("AZURE_VISION_CAPTION") == "1"
    failed = 0
    cases = {"error screen": picture("ERROR E202", "Belt motor fault"),
             "name plate": picture("Model: HI-SCAN 6040", "Serial 64DV-0825", dark=False),
             "blank wall": picture(dark=False)}
    for name, data in cases.items():
        started = time.time()
        try:
            got = reader.read(data, "image/jpeg")
            print(f"[vision] {name}: codes={list(got.error_codes)} model={got.model!r} tags={list(got.tags)[:5]} "
                  f"caption={got.caption!r} text={got.visible_text[:60]!r} ({time.time() - started:.1f}s)")
        except Exception as exc:  # noqa: BLE001 - this is a check script: report and go on
            failed += 1
            print(f"[vision] {name}: FAILED {type(exc).__name__}: {exc}")
        verdict = safety.check_image(data)
        print(f"[safety] {name}: allowed={verdict.allowed} reasons={verdict.reasons}")
        failed += not verdict.allowed
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
