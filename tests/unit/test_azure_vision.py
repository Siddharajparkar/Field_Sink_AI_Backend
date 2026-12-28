"""Vision port: Azure AI Vision over HTTPS (mock transport), the code reading rules, and how vision.extract picks the
reader. No Azure call is made."""
import struct

import httpx
import pytest

from app.modules.agents.graphs.copilot import vision
from app.providers import registry
from app.providers.llm.fake import FakeLLM
from app.providers.vision import azure as vision_azure
from app.providers.vision.azure import AzureVision, VisionUnavailable, codes_and_model
from app.providers.vision.fake import FakeVision
from app.providers.vision.interface import PhotoReading
from app.providers.vision.llm import LlmVision


def jpeg():
    def seg(marker, body):
        return bytes([0xFF, marker]) + struct.pack(">H", len(body) + 2) + body
    return (b"\xff\xd8" + seg(0xE0, b"JFIF\x00") + seg(0xE1, b"Exif\x00\x00GPS-SECRET")
            + seg(0xDA, b"\x00") + b"PIXELS" + b"\xff\xd9")


def read_result(*lines, caption=None):
    body = {"readResult": {"blocks": [{"lines": [{"text": t} for t in lines]}]}}
    if caption:
        body["captionResult"] = {"text": caption, "confidence": 0.8}
    return body


def vision_with(handler, caption=False):
    return AzureVision(httpx.Client(transport=httpx.MockTransport(handler)), "https://cv.example.invalid/", "KEY",
                       caption)


def test_the_request_is_raw_bytes_with_the_key_and_the_read_feature():
    seen = []

    def handler(request: httpx.Request):
        seen.append(request)
        return httpx.Response(200, json=read_result("ERROR E126", "Model: HI-SCAN 6040"))

    reading = vision_with(handler).read(b"IMAGE", "image/jpeg")
    req = seen[0]
    assert req.url.path == "/computervision/imageanalysis:analyze"
    assert req.url.params["api-version"] == "2024-02-01" and req.url.params["features"] == "read,tags"
    assert req.headers["Ocp-Apim-Subscription-Key"] == "KEY"
    assert req.headers["Content-Type"] == "application/octet-stream" and req.content == b"IMAGE"
    assert reading == PhotoReading(("E126",), "HI-SCAN 6040", "ERROR E126 Model: HI-SCAN 6040")


def test_a_caption_is_asked_for_only_when_switched_on_and_leads_the_text():
    seen = []

    def handler(request: httpx.Request):
        seen.append(request.url.params["features"])
        return httpx.Response(200, json=read_result("E-202", caption="a control panel with a red light"))

    reading = vision_with(handler, caption=True).read(b"IMAGE", "image/png")
    assert seen == ["read,tags,caption"]
    assert reading.visible_text == "a control panel with a red light E-202" and reading.error_codes == ("E-202",)


@pytest.mark.parametrize("lines, codes", [
    (["Fault code: 105"], ()),                          # a bare number has not the shape of a code
    (["ALARM F12", "err-105 pressure"], ("F12", "ERR-105")),
    (["E202 E202"], ("E202",)),                         # repeated once
    (["Serial SN12345", "Unit A1"], ()),                # code-shaped words on a line with no error word
    (["WARNING: HP3 high pressure"], ("HP3",)),
    ([], ()),
])
def test_only_code_shaped_words_on_an_error_line_or_starting_with_e_err_f_count(lines, codes):
    assert codes_and_model(lines)[0] == codes


def test_a_model_is_read_only_after_a_model_label():
    assert codes_and_model(["Model No. XR-200 Pro"])[1] == "XR-200 Pro"
    assert codes_and_model(["XR-200 Pro"])[1] is None


@pytest.mark.parametrize("response", [httpx.Response(401, json={"error": {"code": "401"}}),
                                      httpx.Response(200, content=b"not json")])
def test_a_refusal_or_a_bad_answer_is_reported_as_unavailable(response):
    with pytest.raises(VisionUnavailable):
        vision_with(lambda request: response).read(b"IMAGE", "image/jpeg")


def test_a_timeout_is_reported_as_unavailable():
    def handler(request):
        raise httpx.ReadTimeout("slow", request=request)
    with pytest.raises(VisionUnavailable):
        vision_with(handler).read(b"IMAGE", "image/jpeg")


def test_an_image_over_the_service_limit_is_not_sent():
    sent = []
    with pytest.raises(ValueError):
        vision_with(lambda r: sent.append(r) or httpx.Response(200, json={})).read(
            b"0" * (vision_azure.MAX_BYTES + 1), "image/jpeg")
    assert sent == []


def test_create_needs_the_endpoint_and_the_key(monkeypatch):
    monkeypatch.delenv("AZURE_VISION_ENDPOINT", raising=False)
    monkeypatch.delenv("AZURE_VISION_KEY", raising=False)
    with pytest.raises(RuntimeError, match="AZURE_VISION_ENDPOINT"):
        vision_azure.create()
    monkeypatch.setenv("AZURE_VISION_ENDPOINT", "https://cv.example.invalid")
    monkeypatch.setenv("AZURE_VISION_KEY", "KEY")
    monkeypatch.setenv("AZURE_VISION_CAPTION", "1")
    adapter = vision_azure.create()
    assert adapter.caption and adapter.endpoint == "https://cv.example.invalid"


def test_the_port_is_registered_with_a_fake_the_guard_refuses():
    assert "vision" in registry.PORTS
    assert registry.is_fake("vision", "fake") and not registry.is_fake("vision", "azure")
    assert not registry.is_fake("vision", "llm")


def test_by_default_the_chat_model_the_caller_holds_reads_the_photo():
    llm = FakeLLM()
    reader = vision.reader(llm)
    assert isinstance(reader, LlmVision) and reader.llm is llm


def test_extract_keeps_only_clean_codes_whichever_reader_answered(monkeypatch):
    fake = FakeVision(PhotoReading(("e126", "drop table", "E126", "F1", "E2", "E3", "E4", "E5"),
                                   "HI-SCAN <b>6040</b>", "x" * 900))
    monkeypatch.setattr(vision, "reader", lambda llm: fake)
    facts = vision.extract(FakeLLM(), lambda t, u: jpeg(), "T-1", "U-1")
    assert facts.error_codes == ("E126", "F1", "E2", "E3", "E4")
    assert facts.model == "HI-SCAN b6040b" and len(facts.visible_text) == 500 and fake.calls == 1


def test_the_reader_gets_the_photo_without_its_metadata(monkeypatch):
    got = []

    class Spy:
        def read(self, image, content_type):
            got.append((image, content_type))
            return PhotoReading()

    monkeypatch.setattr(vision, "reader", lambda llm: Spy())
    vision.extract(FakeLLM(), lambda t, u: jpeg(), "T-1", "U-1")
    assert b"SECRET" not in got[0][0] and b"PIXELS" in got[0][0] and got[0][1] == "image/jpeg"


def test_a_model_reply_that_is_not_json_is_a_photo_error():
    with pytest.raises(vision.PhotoError, match="could not be read"):
        vision.extract(FakeLLM(replies=["no idea"]), lambda t, u: jpeg(), "T-1", "U-1")


def test_tags_are_kept_only_when_the_service_is_sure_of_them():
    body = {**read_result("ERROR E126"), "tagsResult": {"values": [{"name": "screen", "confidence": 0.93},
                                                                   {"name": "banana", "confidence": 0.2}]}}
    reading = vision_with(lambda request: httpx.Response(200, json=body)).read(b"IMAGE", "image/jpeg")
    assert reading.tags == ("screen",)


def test_a_busy_service_is_asked_again_after_the_wait_it_names(monkeypatch):
    monkeypatch.setattr("app.providers.vision.azure.time.sleep", lambda s: None)
    answers = [httpx.Response(429, headers={"retry-after": "1"}), httpx.Response(503), httpx.Response(200, json=read_result("ERROR E126"))]
    calls = []

    def handler(request: httpx.Request):
        calls.append(1)
        return answers[len(calls) - 1]

    assert vision_with(handler).read(b"IMAGE", "image/jpeg").error_codes == ("E126",)
    assert len(calls) == 3

    calls.clear()
    answers[:] = [httpx.Response(500)] * 3
    with pytest.raises(VisionUnavailable):
        vision_with(handler).read(b"IMAGE", "image/jpeg")
    assert len(calls) == 3  # two retries, then it gives up and the fallback reader is used
