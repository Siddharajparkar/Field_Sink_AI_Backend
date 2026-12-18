"""Azure AI Content Safety adapter for the Guard port (task 166), over plain HTTPS (no extra SDK package).

Input text goes through Prompt Shields (jailbreak and prompt-injection attacks) and the harm categories; output text
goes through the harm categories only. Environment variables (names only): AZURE_CONTENT_SAFETY_ENDPOINT,
AZURE_CONTENT_SAFETY_KEY. Optional: AZURE_CONTENT_SAFETY_BLOCK_SEVERITY (0, 2, 4 or 6; default 4: medium and above is
blocked), AZURE_CONTENT_SAFETY_TIMEOUT_SECONDS (default 10).

FAIL CLOSED: if the service cannot be reached or answers badly, the text is NOT allowed (reason "guard unavailable").
A safety check that silently lets everything through when it is down is worse than a short outage.
"""
import os

import httpx

from app.providers.guard.interface import GuardResult

IS_FAKE = False
API_VERSION = "2024-09-01"
CATEGORIES = ("Hate", "SelfHarm", "Sexual", "Violence")
SEGMENT_CHARS = 10_000  # the service limit for one text
MAX_SEGMENTS = 5  # a longer text is refused, not partly checked
DEFAULT_BLOCK_SEVERITY = 4
DEFAULT_TIMEOUT_SECONDS = 10.0


class AzureGuard:
    def __init__(self, client: httpx.Client, endpoint: str, key: str, block_severity: int = DEFAULT_BLOCK_SEVERITY):
        self.client = client
        self.endpoint = endpoint.rstrip("/")
        self.headers = {"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/json"}
        self.block_severity = block_severity

    def _post(self, operation: str, body: dict) -> dict:
        resp = self.client.post(f"{self.endpoint}/contentsafety/text:{operation}", params={"api-version": API_VERSION},
                                headers=self.headers, json=body)
        resp.raise_for_status()
        return resp.json()

    def check(self, text: str, *, direction: str = "input") -> GuardResult:
        if direction not in ("input", "output"):
            raise ValueError("direction must be 'input' or 'output'")
        if not text.strip():
            return GuardResult(allowed=True)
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
    return AzureGuard(httpx.Client(timeout=timeout), endpoint, key, severity)
