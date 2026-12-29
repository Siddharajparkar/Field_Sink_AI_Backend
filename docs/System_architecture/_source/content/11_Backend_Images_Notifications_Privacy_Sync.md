# Backend: Photos, Notifications, Privacy Erase, Offline Sync and the Mock Service System

## 1. What this part is, in simple words
Small but important modules: how a **photo** is accepted and read, how people are **notified**, how a person's data is **erased** and old data expires, how an engineer's **offline notes** are replayed, and the **mock service system** that stands in for a client's own software.

## 2. Architecture diagram
```mermaid
flowchart TD
  UP["POST /uploads"] --> AC["access: who may upload"]
  AC --> PR["clean JPEG: sniff, pixel limit, decode, new image"]
  PR --> CK["proof checks: flags only"]
  PR --> BL[("private blob + app.uploads row")]
  BL --> JB["job analyse_upload"]
  JB --> AN[("app.upload_analysis")]
  AN --> USE["Triage, FIXORA, screens"]
  EV["Backend events"] --> NT["notifications service"]
  NT --> DBN[("app.notifications")] --> SSE["GET /notifications and SSE stream"]
  OFF["Offline engineer"] --> SB["POST /sync/batch: job.notes"]
```

## 3. Photos (`app/modules/images`)
**Routes:** `POST /uploads` (`createUpload`, multipart: `file`, `ticket_id`, `kind`, `consent`), `GET /uploads/{id}/link` (`getUploadLink`, short-lived read link), `GET /tickets/{id}/photo-findings` (`listPhotoFindings`), `POST /uploads/{id}/reading` (`confirmPhotoReading`).
**Who may upload or view (`access.py`):** lead and admin any existing ticket; customer own tickets; engineer tickets with a work order assigned to them; nobody else.
**Upload steps (`service.py`):** size-capped read while streaming (`images.max_upload_mb`, 10) → access check → `processing.to_clean_jpeg`: sniff the real type from the first bytes (JPEG or PNG), check pixel count **before** decoding (`images.max_pixels`, 40 million, bomb guard), decode fully, apply EXIF rotation, flatten transparency on white, **copy only pixels into a new image** (so EXIF, GPS, XMP, ICC and text chunks never survive), save as JPEG at `images.jpeg_quality` (90) → store in private blob → row in `app.uploads`. If the row cannot be written the blob file is deleted (no orphan). Read links last `images.link_ttl_seconds` (300) and are never stored or logged.
**Proof checks (`checks.py`):** flag, never refuse: "edited with a photo program", "taken long before it was sent" (`proof.max_photo_age_hours`), "blurry or blank" (`proof.min_sharpness`), a perceptual hash (64-bit difference hash) to spot repeats, and a distance check between photo places.
**Reading (`analysis.py`, job `analyse_upload`):** the vision adapter reads error codes, the model on the label, and dark or blurry; saved once in `app.upload_analysis`. A code counts only if the machine's catalogue has it, the rest is kept as `unknown_codes` so the person can be asked. A photo that cannot be read is saved as such and never blocks a ticket. `vision.max_per_ticket` (10) limits reads; `vision.fallback` lets the chat model read when Azure Vision fails; `vision.analyse_on_upload` (true).

## 4. Notifications (`app/modules/notifications`)
Kinds include `ticket_done`, `approval_needed`, `escalation`, `ticket_created`, `ticket_resolved`, `job_assigned`, `job_done` (see `models.py`). With a database, notices are rows of `app.notifications` (decision D-043) so they survive a restart; without one they are in memory and also go out through the notifier port. `GET /notifications`, `POST /notifications/{id}/read`, and `GET /notifications/stream` (server-sent events, so the bell updates live). `notify_role("lead", ...)` tells every lead. Notifier adapters: `inapp` (a row only, no email), `azure` (Azure Communication email, needs `AZURE_COMMUNICATION_CONNECTION_STRING`, `AZURE_EMAIL_SENDER`), `fake`.

## 5. Offline sync (`app/modules/sync`)
`POST /sync/batch` (`syncBatch`) takes `items` each with `op_id`, `type`, `payload`. Only type `job.notes` exists: it saves the note for the work order under the signed-in engineer's rights (`tk.save_notes`). Results per item: `applied`, or `rejected` with a detail (unknown type, empty note, not found, conflict, permission). Saving the same note again leaves the same row, so a replay is safe. Anything other than notes: **Not found in code**.

## 6. Privacy and retention (`app/modules/privacy`, job `retention`)
- `erase(engine, who, confirm, blobs, ingest)` finds a person (by user id, contact id, e-mail address or phone number), counts what would change inside one transaction, and **rolls back unless confirmed**, so the preview equals the real run. Run by hand: `scripts/erase_person.py`. Nothing is scheduled. Replaced by `[erased]`: personal fields. Kept: tickets and work orders themselves (machine service history) without the person's details. Skipped tables: `config_values`, `config_history`, `prompts`, `policy_rules`. Uploads and blob files are removed.
- `expire(engine, months, confirm, ...)` clears old personal records. The daily `retention` job (handler `jobs/handlers/retention.py`) uses `retention.months` (default **3**): closed or cancelled tickets with their chats, photos, readings, AI runs and timeline, and notifications, are removed after that.

## 7. Mock service system (`app/modules/mock_sms`)
A stand-in for a client's own service software. Run alone with `python -m app.modules.mock_sms`; it listens on `SERVICE_SYSTEM_HOST:SERVICE_SYSTEM_PORT`, every call needs the key `SERVICE_SYSTEM_API_KEY` in header `X-API-Key`, and it reads and writes schema `svc`. FieldServe calls it when `SERVICE_SYSTEM_URL` is set (adapter `service_system/azure.py`). `service.py` is the database facade used by the `sms` MCP server. `work_order_controls.py` has an in-memory idempotency and version ledger (dev and test only; production needs the database ledger).

## 8. Configuration
| Setting | Default | If wrong |
|---|---|---|
| `images.max_upload_mb` | 10 | larger files refused |
| `images.max_pixels` | 40000000 | huge images refused |
| `images.jpeg_quality` | 90 | |
| `images.link_ttl_seconds` | 300 | links expire too soon or too late |
| `proof.max_photo_age_hours`, `proof.min_sharpness` | 24, 20 | too many or too few flags |
| `vision.analyse_on_upload`, `vision.max_per_ticket`, `vision.fallback`, `vision.safety_check`, `vision.min_brightness`, `vision.min_sharpness` | true, 10, true, true, 35, 15 | |
| `vision.cost_per_call` | unset, developer-only | |
| `retention.months` | 3 | data kept shorter or longer than agreed |
| `ADAPTERS__VISION`, `ADAPTERS__BLOBSTORE`, `ADAPTERS__NOTIFIER` | `llm`, `fake`, `fake` | |
| `SERVICE_SYSTEM_URL`, `SERVICE_SYSTEM_API_KEY`, `SERVICE_SYSTEM_HOST`, `SERVICE_SYSTEM_PORT` | see Setup | mock not reachable |

## 9. Edge cases
| Problem | Handling | Where |
|---|---|---|
| Fake image or decompression bomb | type sniffed, pixel count checked first | `processing.py` |
| Photo hides GPS or edit marks | metadata removed from the stored copy; flags read before removal | `processing.py`, `checks.inspect` |
| Database write fails after blob saved | blob deleted | `images/service.py` |
| Vision service down | fallback to chat model, else saved as unreadable | `analysis.py` |
| Unknown error code on photo | kept as unknown, person asked | `analysis.py` |
| Same offline note sent twice | same row, no duplicate | `sync/router.py` |
| Erase run by mistake | preview rolled back unless `confirm` | `privacy/erase.py` |
| Name not known to the database in free text | **Partly handled** (documented limit) | `learning/pii.py` |
| Erase not scheduled | **Not handled** (manual script by design) | `privacy/erase.py` |
