# images

**Owner:** M5

## What it does
Image uploads as evidence for a ticket (task FSA-401): checks the file by its content, re-encodes it as a
clean JPEG (no EXIF, GPS, XMP, comments), stores it in private Blob storage by ticket, saves the record and
both SHA-256 hashes in `app.uploads`, and hands out short-lived read-only links.
Later: perceptual hash and reuse checks (641, 642), vision (640), retention.

## Routes (C1)
| Route | Who | What |
|---|---|---|
| `POST /uploads` | customer, engineer | multipart/form-data: `file` (JPEG or PNG), `ticket_id`, optional `kind`, `consent`. 201 with the record. |
| `GET /uploads/{id}` | customer, engineer, lead | the record (never the Blob path) |
| `GET /uploads/{id}/link` | customer, engineer, lead | `{upload_id, url, expires_at, expires_in}`; read-only, one file, expiry from config |

Errors are RFC 7807: 413 too big, 415 not JPEG/PNG (by content), 422 empty, corrupt or too many pixels or bad
`ticket_id`, 404 no such ticket or upload, 403 not your ticket, 503 storage down on upload, 502 link failed.

## Who may upload or view
lead/admin: any ticket. customer: tickets of their own customer (`app.users.contact_id` ->
`svc.customer_contacts`). engineer: tickets with a work order assigned to them. See `access.py`.

A photo is always optional: for the customer (Intake never asks for one) and for the engineer (a Copilot question works
without one).

For the Copilot (M3, task 185): `build_fix_graph(..., load_photo=get_images_service().photo_loader(viewer))`. The old
`vision.blob_loader` looks in a folder that this module does not use.

On Postgres the lookups run as the system, because row-level security hides every row when no caller is set. The
person's access is checked in `access.py` before anything is stored or returned.

## Files
- `processing.py` sniff, decode, rotate, flatten, re-encode (pure functions)
- `access.py` ticket checks (Postgres, or the C7 fixtures without a database)
- `repository.py` `app.uploads` rows (Postgres, or memory without a database)
- `service.py` the flow, including Blob clean-up when the row cannot be written
- `router.py` thin routes; caps the body size while it streams in

## Settings
Config (C5): `images.max_upload_mb` (10), `images.max_pixels` (40,000,000), `images.jpeg_quality` (90),
`images.link_ttl_seconds` (300).
Blob: `ADAPTERS__BLOBSTORE=azure_entra` with `AZURE_STORAGE_ACCOUNT_URL` + `AZURE_STORAGE_CONTAINER`
(managed identity, user delegation SAS, preferred), or `ADAPTERS__BLOBSTORE=azure` with
`AZURE_STORAGE_CONNECTION_STRING` + `AZURE_STORAGE_CONTAINER` (account key). Default `fake` (memory, dev only).

## How to run
```
uv run uvicorn app.main:app --reload   (then open http://127.0.0.1:8000/docs)
```

## How to test
```
uv run pytest -q tests/images tests/unit/test_azure_entra_blob.py tests/integration/test_images_pg.py
```

## Rules
- Other modules call this module's Python functions (`service.py`), never its tables.
- Agents never write SQL.
- Foundation code (`app/core`, `app/providers`, `app/db`) never imports this module.
- Never log or store a link URL; never use the client's filename in a path.
