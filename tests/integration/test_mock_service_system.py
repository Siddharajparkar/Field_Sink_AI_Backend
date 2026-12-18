"""The mock service system over its own API: a key is needed, records are served, FieldServe can read through it."""
from fastapi.testclient import TestClient

from app.modules.mock_sms import service as sms
from app.modules.mock_sms.api import create_app
from tests.integration.test_ticket_api import api  # noqa: F401  (the fixture)


def test_key_records_and_new_ticket(api, monkeypatch):  # noqa: F811
    _client, engine, _hdr = api
    monkeypatch.setattr("app.modules.mock_sms.service.get_engine", lambda: engine)
    server = TestClient(create_app("k" * 16))
    key = {"X-API-Key": "k" * 16}
    assert server.get("/assets/a1").status_code == 401
    assert server.get("/assets/a1", headers={"X-API-Key": "wrong"}).status_code == 401
    assert server.get("/assets/a1", headers=key).json()["asset_id"] == "a1"
    assert server.get("/assets/nothing", headers=key).status_code == 404
    assert [a["asset_id"] for a in server.get("/assets?customer_id=c-1", headers=key).json()] == ["a1"]
    for path in ("/engineers", "/engineers/e-1", "/assets/a1/history", "/work-orders", "/parts/p-none/stock"):
        assert server.get(path, headers=key).status_code == 200, path
    made = server.post("/tickets", headers=key, json={"customer_id": "c-1", "asset_id": "a1", "summary": "x"})
    assert made.status_code == 201
    assert server.get(f"/tickets/{made.json()['ticket_id']}", headers=key).status_code == 200
    bad = {"customer_id": "no", "asset_id": "no", "summary": "x"}
    assert server.post("/tickets", headers=key, json=bad).status_code == 422
    assert sms.get_asset("a1")["asset_id"] == "a1"
