# Connecting a real service system

FieldServe talks to the company's service software through `ServiceSystemPort`
(`app/providers/service_system/interface.py`). Today the stand-in is the mock server (`python -m app.modules.mock_sms`).
A real system, or an adapter in front of it, must answer these with the `X-API-Key` header. The exact fields are on
the mock server's `/docs` page.

| Call | Returns |
|---|---|
| `GET /assets?customer_id=`, `GET /assets/{id}` | the machines |
| `GET /assets/{id}/history`, `GET /assets/{id}/contract` | past repairs and the service contract |
| `GET /parts/{id}/stock` | stock per depot |
| `GET /engineers`, `GET /engineers/{id}` | engineers and their certificates |
| `GET /tickets`, `GET /tickets/{id}`, `POST /tickets` | tickets |
| `GET /work-orders`, `GET /work-orders/{id}` | work orders |

Set `SERVICE_SYSTEM_URL` and `SERVICE_SYSTEM_API_KEY`. Only the agent tools' asset, contract and stock look-ups use it
today; screens, triage and assignment still read FieldServe's own tables.
