# Inventory & Email Automation

An inventory system that reads its own customer email. Orders and product
questions arrive in an inbox; the backend classifies each one, answers the
product questions from the live catalogue using retrieval, drafts a reply, and
surfaces everything on a dashboard alongside stock levels.

FastAPI + SQLite on the back, Next.js on the front, LangChain + FAISS for the
retrieval layer.

---

## The idea

A small supplier's catalogue lives in a spreadsheet and their orders arrive as
email. Both facts are unglamorous and neither is going to change. So rather than
migrating anyone onto a new system, this treats the spreadsheet as the source of
truth and the inbox as the queue.

```
Google Sheet (catalogue)                  Inbox
        │                                   │
        │ sync                              │ fetch
        ▼                                   ▼
   SQLite  ◄────────────────────────  classify (LLM)
   inventory                                │
        │                        ┌──────────┴──────────┐
        │ chunk + embed          │                     │
        ▼                   Order Request        Product Inquiry
   FAISS index                   │                     │
        │                        │                     │ retrieve
        └────────────────────────┼─────────────────────┘ from catalogue
                                 ▼
                        draft reply (LLM)
                                 │
                                 ▼
                    SQLite  ──►  Next.js dashboard
                                 stock · emails · low-stock alerts
```

The retrieval step is the part that matters. A product question gets answered
from the catalogue that is actually in stock right now, not from whatever the
model remembers about the product line — and the prompt instructs it to say it
is unsure rather than invent a product that does not exist.

---

## Layout

```
backend/
  app/main.py               FastAPI app, 5 data endpoints + auth router
  app/config.py             settings; required secrets have no defaults
  app/models.py             pydantic request/response models
  app/db_models.py          SQLAlchemy tables (inventory, emails, users)
  app/database.py           engine + session factory
  app/auth/jwt_handler.py   JWT issue + verify (HS256, 60 min)
  app/routes/auth_router.py /auth/login, /auth/register
  app/services/auth_service.py   bcrypt password hashing
  app/services/inventory.py      Google Sheets → SQLite sync
  app/services/gmail_client.py   inbox fetch
  app/services/emails.py         the processing pipeline
  app/services/llm.py            FAISS index, classification, reply drafting

frontend/
  src/app/login/page.tsx              login
  src/app/dashboard/page.tsx          summary tiles
  src/app/dashboard/inventory/page.tsx stock table
  src/app/dashboard/emails/page.tsx   processed mail
  src/lib/api.ts                      typed API client
```

## API

| Method | Path | Auth | |
|---|---|---|---|
| `POST` | `/auth/register` | — | create an account |
| `POST` | `/auth/login` | — | exchange credentials for a JWT |
| `GET` | `/inventory` | required | current stock |
| `POST` | `/inventory/sync` | required | force re-sync from the sheet |
| `GET` | `/emails` | required | stored email records |
| `POST` | `/emails/process` | required | process new mail (background task) |
| `GET` | `/dashboard/summary` | required | counts, stock total, low-stock alerts |

Every data endpoint requires a bearer token. Only the two auth routes are open.

---

## Running it

**Backend**

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env        # then fill it in
uvicorn app.main:app --reload
```

`JWT_SECRET` and `INVENTORY_DOC_ID` are required and deliberately have no
defaults — the app raises on startup if either is missing, rather than falling
back to a placeholder signing key. Generate the secret with
`openssl rand -hex 32`.

On startup the app creates its tables, syncs inventory from the sheet, and builds
the FAISS index over the product catalogue. Interactive docs at
`http://localhost:8000/docs`.

**Frontend**

```bash
cd frontend
npm install
cp .env.local.example .env.local     # NEXT_PUBLIC_API_BASE
npm run dev
```

---

## Notes and limitations

This is a working prototype, not a production system. Known rough edges, stated
rather than hidden:

- **SQLite with `check_same_thread=False`.** Fine for a single process; would
  need Postgres before any real concurrency.
- **The FAISS index is rebuilt in-process on startup** and held in a module
  global. A catalogue change mid-run is not reflected until restart or a
  `/inventory/sync`.
- **`create_user` does not check for an existing email** before inserting, so a
  duplicate registration surfaces as a database integrity error rather than a
  clean 409.
- **No test suite.** The retrieval and classification paths are the ones that
  would most benefit from one.
- **Email sending is not wired up** — replies are generated and stored, not
  dispatched.

## Licence

MIT — see [LICENSE](LICENSE).
