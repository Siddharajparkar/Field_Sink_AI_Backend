"""Check that every Azure service the backend uses answers, with one tiny real call each. Prints PASS or FAIL, no secrets.

    uv run python -m scripts.azure_check

Run by itself it loads the secrets from Key Vault first (needs `az login`). scripts.run_local_azure runs the same check
before the backend starts, so a missing key or a wrong address stops the start with a clear line instead of failing in
the middle of a customer's chat. Each call costs a fraction of a cent: one short model answer, one embedding, one safety
check on a text and on a picture, one picture read, and one small file written to the storage and deleted again.
"""
import io
import sys
import time
import uuid
from collections.abc import Callable

from PIL import Image, ImageDraw, ImageFont

Result = tuple[str, bool, str]


def _picture() -> bytes:
    image = Image.new("RGB", (600, 300), (235, 235, 230))
    ImageDraw.Draw(image).text((30, 100), "ERROR E202", fill=(30, 30, 30), font=ImageFont.load_default(size=60))
    out = io.BytesIO()
    image.save(out, "JPEG", quality=90)
    return out.getvalue()


def _llm() -> str:
    from app.providers.llm import azure

    got = azure.create().complete([{"role": "user", "content": "Answer with the single word: ready"}])
    return f"answered ({got.tokens_in}+{got.tokens_out} tokens)"


def _embedder() -> str:
    from app.providers.embedder import azure

    vector = azure.create().embed(["the belt motor is not turning"])[0]
    return f"{len(vector)} numbers"


def _safety() -> str:
    from app.providers.guard import azure

    guard = azure.create()
    text = guard.check("The conveyor is making a loud noise.")
    image = guard.check_image(_picture())
    if not (text.allowed and image.allowed):
        raise RuntimeError("an harmless text or picture was refused")
    return "text and picture checked"


def _vision() -> str:
    from app.providers.vision import azure

    got = azure.create().read(_picture(), "image/jpeg")
    return f"read codes {list(got.error_codes) or 'none'}"


def _storage() -> str:
    from app.providers.blobstore import azure

    store, path = azure.create(), f"healthcheck/{uuid.uuid4().hex}.txt"
    store.put(path, b"ok", "text/plain")
    try:
        if store.get(path) != b"ok":
            raise RuntimeError("the file read back is not the file written")
    finally:
        store.delete(path)
    return "wrote, read and deleted a file"


CHECKS: list[tuple[str, Callable[[], str]]] = [
    ("model (chat)", _llm), ("embeddings", _embedder), ("content safety", _safety),
    ("vision", _vision), ("blob storage", _storage),
]


def run() -> list[Result]:
    """Every check, with what it found. A check that fails does not stop the others."""
    results: list[Result] = []
    for name, check in CHECKS:
        started = time.time()
        try:
            detail = check()
            results.append((name, True, f"{detail} ({time.time() - started:.1f}s)"))
        except Exception as exc:  # noqa: BLE001 - a check script reports every failure and goes on
            results.append((name, False, f"{type(exc).__name__}: {str(exc)[:160]}"))
    return results


def report(results: list[Result]) -> bool:
    for name, ok, detail in results:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name:<15} {detail}", flush=True)
    return all(ok for _, ok, _ in results)


def main() -> int:
    from scripts import run_local_azure

    run_local_azure.load_azure_environment()
    print("Azure services:", flush=True)
    return 0 if report(run()) else 1


if __name__ == "__main__":
    sys.exit(main())
