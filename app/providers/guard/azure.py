"""Azure AI Content Safety adapter for the Guard port (task 166), over plain HTTPS (no extra SDK package).

Input text goes through Prompt Shields (jailbreak and prompt-injection attacks) and the harm categories; output text
goes through the harm categories only. Azure does not know our work rules (bypassing an interlock, passwords, other
customers' data), so the question rules of the local guard are checked on input first. Environment variables (names only): AZURE_CONTENT_SAFETY_ENDPOINT,
AZURE_CONTENT_SAFETY_KEY. Optional: AZURE_CONTENT_SAFETY_BLOCK_SEVERITY (0, 2, 4 or 6; default 4: medium and above is
blocked), AZURE_CONTENT_SAFETY_TIMEOUT_SECONDS (default 10).

FAIL CLOSED: if the service cannot be reached or answers badly, the text is NOT allowed (reason "guard unavailable").
A safety check that silently lets everything through when it is down is worse than a short outage.
"""
import os
import re
import time

import httpx

from app.providers.guard.interface import GuardResult
from app.providers.guard.local import QUESTION_RULES, hides_instructions

IS_FAKE = False
API_VERSION = "2024-09-01"
CATEGORIES = ("Hate", "SelfHarm", "Sexual", "Violence")
SEGMENT_CHARS = 10_000  # the service limit for one text
MAX_SEGMENTS = 5  # a longer text is refused, not partly checked
DEFAULT_BLOCK_SEVERITY = 4
DEFAULT_TIMEOUT_SECONDS = 10.0
DEFAULT_RETRIES = 3  # the service answers 429 (Retry-After: 1) when asked too often; it is asked again, not refused
MAX_WAIT_SECONDS = 2.0


IMAGE_LIMIT_BYTES = 3_000_000  # the service takes about 4 MB of base64


def _for_safety(image: bytes) -> bytes:
    """A smaller copy of a big picture, for the check only; the stored picture is untouched."""
    if len(image) <= IMAGE_LIMIT_BYTES:
        return image
    import io

    from PIL import Image
    with Image.open(io.BytesIO(image)) as pic:
        pic = pic.convert("RGB")
        pic.thumbnail((1600, 1600))
        out = io.BytesIO()
        pic.save(out, "JPEG", quality=80)
    return out.getvalue()


class AzureGuard:
    def __init__(self, client: httpx.Client, endpoint: str, key: str, block_severity: int = DEFAULT_BLOCK_SEVERITY,
                 retries: int = DEFAULT_RETRIES):
        self.client = client
        self.retries = retries
        self.endpoint = endpoint.rstrip("/")
        self.headers = {"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/json"}
        self.block_severity = block_severity

    def _post(self, operation: str, body: dict, kind: str = "text") -> dict:
        for attempt in range(self.retries + 1):
            resp = self.client.post(f"{self.endpoint}/contentsafety/{kind}:{operation}", params={"api-version": API_VERSION},
                                    headers=self.headers, json=body)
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

    def check_documents(self, texts: list[str]) -> list[bool]:
        """Prompt Shields over retrieved passages, five at a time. Unreachable: the local rules decide, so one outage
        does not empty every search."""
        safe = [not hides_instructions(t) for t in texts]
        for start in range(0, len(texts), 5):
            batch = [t[: SEGMENT_CHARS // 5] for t in texts[start:start + 5]]
            try:
                found = self._post("shieldPrompt", {"userPrompt": "search results", "documents": batch})
                for offset, item in enumerate(found.get("documentsAnalysis", [])):
                    safe[start + offset] &= not item.get("attackDetected")
            except (httpx.HTTPError, ValueError, KeyError):
                continue
        return safe

    def check_image(self, image: bytes) -> GuardResult:
        """Content Safety image analysis (harm categories). Fail closed, like the text check."""
        import base64
        try:
            analysis = self._post("analyze", {"image": {"content": base64.b64encode(_for_safety(image)).decode()},
                                              "categories": list(CATEGORIES), "outputType": "FourSeverityLevels"},
                                  kind="image")
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            return GuardResult(allowed=False, reasons=[f"guard unavailable: {type(exc).__name__}"])
        reasons = [f"{i.get('category', 'unknown')} severity {i['severity']}" for i in analysis.get("categoriesAnalysis", [])
                   if int(i.get("severity", 0)) >= self.block_severity]
        return GuardResult(allowed=not reasons, reasons=reasons)

    def check(self, text: str, *, direction: str = "input") -> GuardResult:
        if direction not in ("input", "output"):
            raise ValueError("direction must be 'input' or 'output'")
        if not text.strip():
            return GuardResult(allowed=True)
        if direction == "input":
            ours = [name for name, rule in QUESTION_RULES.items() if re.search(rule, text, re.IGNORECASE)]
            if ours:
                return GuardResult(allowed=False, reasons=ours)
        segments = [text[i:i + SEGMENT_CHARS] for i in range(0, len(text), SEGMENT_CHARS)]
        if len(segments) > MAX_SEGMENTS:
            return GuardResult(allowed=False, reasons=["text too long to check"])
        reasons: list[str] = []
        try:
            for segment in segments:
                if direction == "input":
                    shield = self._post("shieldPrompt", {"userPrompt": segment, "documents": []})
                    if shield.get("userPromptAnalysis", {}).get("attackDetected"):
                        reasons.append("prompt attack detected")
                analysis = self._post("analyze", {"text": segment, "categories": list(CATEGORIES),
                                                  "outputType": "FourSeverityLevels"})
                for item in analysis.get("categoriesAnalysis", []):
                    if int(item.get("severity", 0)) >= self.block_severity:
                        reasons.append(f"{item.get('category', 'unknown')} severity {item['severity']}")
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            return GuardResult(allowed=False, reasons=[f"guard unavailable: {type(exc).__name__}"])
        reasons = list(dict.fromkeys(reasons))
        return GuardResult(allowed=not reasons, reasons=reasons)


def create() -> AzureGuard:
    endpoint, key = os.environ.get("AZURE_CONTENT_SAFETY_ENDPOINT"), os.environ.get("AZURE_CONTENT_SAFETY_KEY")
    if not endpoint or not key:
        raise RuntimeError("Set AZURE_CONTENT_SAFETY_ENDPOINT and AZURE_CONTENT_SAFETY_KEY.")
    timeout = float(os.environ.get("AZURE_CONTENT_SAFETY_TIMEOUT_SECONDS") or DEFAULT_TIMEOUT_SECONDS)
    severity = int(os.environ.get("AZURE_CONTENT_SAFETY_BLOCK_SEVERITY") or DEFAULT_BLOCK_SEVERITY)
    retries = int(os.environ.get("AZURE_CONTENT_SAFETY_RETRIES") or DEFAULT_RETRIES)
    return AzureGuard(httpx.Client(timeout=timeout), endpoint, key, severity, retries)
