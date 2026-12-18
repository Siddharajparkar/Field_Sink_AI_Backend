# Privacy note

**What is kept.** Names, e-mail addresses and phone numbers of users and customer contacts; service tickets; chats with
the assistant; photos of equipment. The application does not collect anyone's live location. Location data inside a
photo file is removed when it is uploaded.

**Consent.** A photo is accepted only after the person ticks the consent box. Who agreed, to which version of the note
(`consent.notice_version`) and when is recorded.

**Outside models.** E-mail addresses and phone numbers are removed from text before it is sent to a real AI model, and
from the application log. Names typed into free text are not recognised there.

**Retention.** `retention.months` (default 12). Nothing is deleted automatically: someone runs the program below.

**Erasure** (permanent; always preview first):

    uv run python -m scripts.erase_person --who someone@example.com
    uv run python -m scripts.erase_person --who someone@example.com --yes
    uv run python -m scripts.erase_person --expired --yes

It removes the person's photos, chats, notifications and sign-in, and replaces their name, e-mail and phone elsewhere,
including the change history (those entries can then not be undone). Tickets and work orders stay as service history.
Database backups and the model provider's own retention are outside this program.
