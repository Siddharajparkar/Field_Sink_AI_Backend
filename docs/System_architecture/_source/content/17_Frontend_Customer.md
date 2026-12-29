# Frontend: The Customer Screens (SERVA chat, equipment, tickets)

## 1. What this part is, in simple words
A customer opens a chat with **SERVA**, says what is wrong, and gets a ticket. They can then watch the ticket, see proof photos, and review the work. Everything is in `src/features/customer-chat`.

## 2. Diagram
```mermaid
flowchart TD
  A["Customer screens<br/>SERVA chat, My tickets,<br/>Ticket status, My equipment"] --> API["API client<br/>chat threads and messages<br/>customer tickets and assets<br/>ticket timeline, job review<br/>uploads"]
  API --> B[("Backend /api/v1")]
  N["SSE notification"] --> A
```

## 3. Screens and features
| Screen | File | Route | API | What it shows or does |
|---|---|---|---|---|
| SERVA chat | `CustomerHome.tsx` | `/customer` | `GET /chat/latest`, `GET /chat/threads`, `GET /chat/threads/{id}`, `POST /chat/threads`, `POST /chat/threads/{id}/messages`, `GET /customer/assets` | continues the last open conversation (within a week), starts a new one, lists earlier chats on request; when a reply carries `ask = equipment` it shows the customer's machines as cards to pick; shows a request for photos after a ticket is raised |
| My tickets | `MyTickets.tsx` | `/customer/tickets` | `GET /customer/tickets` | only this customer's tickets |
| Ticket status | `TicketStatus.tsx` | `/customer/tickets/:id` | `GET /tickets/{id}`, `GET /tickets/{id}/timeline`, `POST /jobs/{id}/review` | progress derived only from the ticket status (`data.ts`), the timeline, the engineer visit, and the **review** after the engineer asks for sign-off (accept, or say the problem is not fixed, which reopens the ticket as a new work order round). A new notification naming the ticket refreshes the page live |
| Proof photos | `ProofPhotos.tsx` | inside status | `GET /tickets/{id}/timeline`, `GET /uploads/{id}/link` | before and after photos as short-lived links; nothing shown when there are none |
| My equipment | `MyEquipment.tsx` | `/customer/equipment` | `GET /customer/assets` | each machine with a simple picture read from its model name |
| Shared | `options.tsx`, `data.ts` | | | chat option buttons, status to progress mapping |
| Shared components | `shared/TicketStory.tsx`, `Party.tsx`, `PhotoCarousel.tsx`, `PhotoReadings.tsx` | | `GET /uploads/{id}/link`, `GET /tickets/{id}/photo-findings`, `POST /uploads/{id}/reading` | what the customer told SERVA plus photos; who the ticket is for; photo readings the person can confirm |
| Photo upload | `images/UploadWidget.tsx` | | `POST /uploads` | after-photo rule: camera only, no gallery or file picker |

## 4. Step by step: raising a ticket
1. The customer types in `CustomerHome`. The text goes to `POST /chat/threads/{id}/messages`.
2. If the reply `ask` is `equipment`, cards for the customer's machines appear; tapping one writes its number or serial into the message box (`options.tsx`).
3. SERVA asks follow-ups, then shows a summary ending "Reply yes to raise this ticket".
4. After "yes" the reply shows the ticket id and priority, and asks for photos (fault, error screen, serial plate). Photos are optional.
5. The ticket appears in My tickets; the status page follows it until the engineer finishes.
6. On the status page, when sign-off is requested, the customer reviews; "not fixed" reopens it.

## 5. Configuration
| Name | Purpose | Default | If wrong |
|---|---|---|---|
| runtime `languages` | languages offered | from `GET /config/runtime` | |
| runtime `limits` | upload and message limits | from server | UI follows the server |
| backend `bot.*`, `tickets.max_open_per_*` | limits that produce the busy or refusal lines the chat shows | see Config Registry | customer sees a plain line |

## 6. Edge cases
| Problem | Handling | Where |
|---|---|---|
| Customer sees another's data | impossible: the API returns only own rows (row-level security) | backend |
| Closed tab in the middle | latest open thread resumed within 7 days | `GET /chat/latest` |
| Safety refusal | the reply is a plain refusal line | backend `chat.py` |
| Duplicate open ticket for same machine | reply links to the existing ticket | intake graph |
| Empty photo area | shows nothing | `ProofPhotos.tsx` |
| After-photo from gallery | blocked by camera-only rule | `UploadWidget.tsx` |
| Chat language | a thread stores a `language` field; a full multi-language screen is **Not found in code** | `chat.py` `create_thread` |
