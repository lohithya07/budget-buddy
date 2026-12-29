# Budget Buddy

**Don't just track money. Understand it.**

An AI-powered financial awareness companion for students and young people who manage pocket
money, allowances or limited personal budgets. You say what you spent — in a sentence, or with
your voice — and Budget Buddy records it, then turns your records into plain-language,
evidence-backed observations about how you actually spend.

> **This repository is the Phase 1–5 build plus the start of Phase 6**: working expense system,
> Sarvam AI parsing (with an offline fallback), analytics, the Explainable Money Mirror, Savings
> Goals, Plan vs Reality, the What-If Simulator, the Weekly Reflection, **voice input in English
> and Telugu**, and a **one-service free deployment** (Docker / Render). Ask Buddy (chat Q&A) and
> a full Telugu interface are still open — see [What is not built yet](#what-is-not-built-yet).

---

## The problem

- People forget to record small expenses, and manual expense forms are a chore.
- People know how much they spent but not where it went.
- Repeated small purchases (snacks, bus fare, tea) are easy to overlook.
- Traditional dashboards show numbers but don't explain them.

## The solution

| You do | Budget Buddy does |
| --- | --- |
| "I spent ₹50 on breakfast, ₹30 on bus fare and ₹60 on snacks." | Extracts three expenses, picks categories, shows them for your confirmation |
| Confirm | Saves them; totals, charts and insights update immediately |
| Open the dashboard | Shows this week vs last week, today, this month, category split and a 14-day chart |
| Open Money Mirror | Shows repeated expenses, the biggest change from last week, and one positive note — each with the records that prove it |
| Set a monthly plan per category | Plan vs Reality compares it with what you have recorded this month, with on-track / close / over status |
| Ask “what if I spent ₹50 less a week on snacks?” | A clearly-hypothetical calculation over 1–52 weeks, based on your recent average |
| Open the Weekly Reflection | Most frequent category, biggest change, repeated expenses, a positive note and one practical opportunity |
| Set a savings goal | A manual tracker: target, saved progress, remaining — no bank connection |

The central rule: **Python calculates every figure; AI only understands your sentence.**
No language model invents an amount, a total or an insight.

---

## Screenshots

| Welcome | Dashboard |
| --- | --- |
| ![Welcome](docs/screenshots/01-welcome-desktop.png) | ![Dashboard](docs/screenshots/02-dashboard-desktop.png) |

| Add expense (confirm) | Money Mirror |
| --- | --- |
| ![Confirm](docs/screenshots/04-add-confirm-desktop.png) | ![Money Mirror](docs/screenshots/06-insights-desktop.png) |

| Records | Settings |
| --- | --- |
| ![Records](docs/screenshots/05-transactions-desktop.png) | ![Settings](docs/screenshots/07-settings-desktop.png) |

Phase 5:

| Weekly reflection | Plan vs Reality |
| --- | --- |
| ![Weekly reflection](docs/screenshots/p5-06-reflection-desktop.png) | ![Plan vs Reality](docs/screenshots/p5-03-plan-desktop.png) |

| What-If simulator | Savings goals |
| --- | --- |
| ![What-If](docs/screenshots/p5-05-whatif-food-desktop.png) | ![Goals](docs/screenshots/p5-02-goals-desktop.png) |

Phone (360 px wide):

| Dashboard | Add expense | Money Mirror | Welcome |
| --- | --- | --- | --- |
| ![Mobile dashboard](docs/screenshots/08-dashboard-mobile.png) | ![Mobile add](docs/screenshots/09-add-mobile.png) | ![Mobile insights](docs/screenshots/10-insights-mobile.png) | ![Mobile welcome](docs/screenshots/11-welcome-mobile.png) |

---

## What is in this build

**Phase 1 — Foundation.** FastAPI backend, React + Vite frontend, SQLite, CORS, health endpoint.

**Phase 2 — Core expense system.** Create / list / filter / edit / delete / clear transactions,
bulk create (all-or-nothing), eight default categories, manual entry form, undo after save.

**Phase 3 — Sarvam AI integration.** Natural-language parsing via Sarvam-105B
(`POST /v2/chat/completions`) and voice-to-text via Saaras v4 (`POST /speech-to-text`). Both sit
behind backend endpoints; the API key never reaches the browser. Without a key, an offline rule
parser handles text entry and voice is disabled with a clear message.

**Phase 4 — Analytics.** Today / this week / this month / all-time totals, category split with
shares, 14-day daily series, week-over-week comparison, recurring-expense detection, and the
Money Mirror insight builder that turns those numbers into evidence-backed cards.

**Phase 5 — Money Mirror complete.** Plan vs Reality (a monthly plan per category compared with
this month's records), the What-If Simulator (hypothetical weekly changes over 1–52 weeks, with a
disclaimer on every result), the Weekly Reflection (most frequent category, biggest change,
repeated expenses, a positive note and one practical opportunity) and Savings Goals (a manual
goal tracker — no bank connection, no interest).

**Phase 6 (started) — Voice in two languages + deployment.** The Add expense screen has a
**Voice language** switch: English or తెలుగు. The choice is sent as `language_code` to
`/api/ai/transcribe` (Saaras v4) and remembered in the browser; the placeholder and recording
hint switch language too. The offline parser now understands Telugu as well — amounts like
“₹50”, “50 రూపాయలు”, Telugu category words (టిఫిన్, బస్, పుస్తకం, మందులు …) and case suffixes
(బస్సుకి → బస్సు) — so a Telugu transcript becomes expenses even without a Sarvam key. And the
repo now deploys as **one service**: FastAPI serves the built React app too (`Dockerfile`,
`render.yaml`), so a single free URL gives the whole product.

| Module (blueprint) | Status in this build |
| --- | --- |
| 1. Talk-to-Track (text + voice, confirmation) | Built |
| 2. Smart Categorisation (8 categories, editable) | Built |
| 3. Smart Dashboard (totals, charts, recent) | Built |
| 4. Ask Your Money (chat Q&A) | Not yet — Phase 6 |
| 5. Explainable Money Mirror (insights + evidence + weekly reflection + Plan vs Reality + What-If) | Built |
| 6. Savings Goals | Built |
| 7. What-If Simulator | Built |
| 8. Multilingual (English, Telugu) | Voice input in English and Telugu; the offline parser understands both; the interface itself is still English |
| 9. Privacy and user control | Built: review, edit, delete, clear all, AI explanation, no bank credentials |

### What is not built yet

- Ask Buddy chat interface (needs a tool/answer design so answers stay data-backed).
- A full Telugu interface (labels, navigation, insights text) — only voice input and parsing are
  Telugu today.
- Saved weekly reflection snapshots (the reflection is computed live from current records).
- Authentication / multi-user — single-user and local by design in this build.

---

## Tech stack

| Layer | Choice |
| --- | --- |
| Frontend | React 18, Vite 5, React Router, Recharts, Lucide icons, hand-written CSS (design system in `frontend/src/index.css`) |
| Backend | Python 3.12, FastAPI, Pydantic v2, httpx |
| Database | SQLite (standard library `sqlite3`; money stored as integer paise) |
| AI | Sarvam-105B chat completions, Saaras v4 speech-to-text; offline rule parser as fallback |

---

## Architecture

```
Browser (React + Vite)
   │  fetch /api/*
   ▼
FastAPI routes  (routes/transactions.py, analytics.py, ai.py, categories.py, demo.py)
   │
   ├─ schemas/     Pydantic validation (amounts, dates, categories)
   ├─ services/    ai_parser.py → sarvam.py (Sarvam-105B)  or  local_parser.py (offline)
   │               demo_data.py (synthetic demo rows)
   ├─ analytics/   calculations.py (totals, splits, recurring, week changes)
   │               insights.py (Money Mirror text from those numbers)
   └─ database/    db.py → SQLite file (backend/data/budget_buddy.db)
```

Request flow for “Add expense”:

1. You type a sentence → `POST /api/ai/parse`.
2. The backend asks Sarvam-105B for strict JSON (or runs the offline parser) and **validates every
   field in Python**: amount > 0 and ≤ ₹1 crore, description non-empty, category mapped to the
   allowed list. Anything unreadable comes back under `unclear`, never guessed.
3. You edit / remove rows on the confirmation screen.
4. `POST /api/transactions/bulk` saves them in one transaction; the toast offers **Undo**.

See [docs/architecture.md](docs/architecture.md) for the data model and design decisions, and
[docs/features.md](docs/features.md) for how each feature is built and where the evidence is.

---

## Project structure

```
budget-buddy/
├── backend/
│   ├── app/
│   │   ├── main.py              FastAPI app, CORS, error handler, /api/health
│   │   ├── config.py            settings from env / backend/.env
│   │   ├── database/db.py       schema, seeding, connection
│   │   ├── schemas/             pydantic models (transaction, ai, analytics)
│   │   ├── routes/              transactions, analytics, ai, categories, demo, goals, budgets
│   │   ├── services/            sarvam.py, ai_parser.py, local_parser.py, demo_data.py
│   │   └── analytics/           calculations.py, insights.py, planning.py, whatif.py, reflection.py
│   ├── tests/                   100 pytest tests (API, parser, voice, Sarvam products, planning)
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── App.jsx, main.jsx    routes + onboarding gate
│   │   ├── index.css            design system (navy / lavender / mint / off-white)
│   │   ├── theme.js             category colours and icons
│   │   ├── services/api.js      the only place that calls the backend
│   │   ├── utils/format.js      INR formatting (en-IN), dates, build stamp
│   │   ├── components/          Layout, SpendChart, CategoryBreakdown, InsightCard, ReflectionCard, MoneyNav, Toast, Modal…
│   │   └── pages/               Welcome, Dashboard, AddExpense, Transactions, Insights, Reflection, WhatIf, Plan, Goals, Settings
│   ├── package.json
│   └── vite.config.js           dev + preview proxy: /api → http://127.0.0.1:8000
├── .devcontainer/
│   ├── devcontainer.json        Codespaces setup (ports, public 5173, postCreateCommand)
│   └── setup.sh                 creates backend/.venv + installs requirements and npm packages
├── start-codespace.sh           starts backend (:8000) and Vite dev server (:5173) together
├── docs/
│   ├── architecture.md
│   ├── features.md
│   ├── DEPLOY.md                free deployment guide (Render, Railway, Docker, Vercel)
│   └── screenshots/
├── Dockerfile                   builds the frontend, then serves app + API from one container
├── render.yaml                  Render Blueprint (free web service)
├── .dockerignore
├── .gitignore
├── LICENSE
└── README.md
```

---

## Getting started

Requirements: **Python 3.11+**, **Node.js 18+**. Two terminals.

### 1. Backend

```bash
cd backend
python -m venv .venv
# Windows:  .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # optional: add SARVAM_API_KEY here
uvicorn app.main:app --reload --port 8000
```

- API docs (Swagger): http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/api/health

The SQLite file and tables are created automatically at `backend/data/budget_buddy.db` on first
start.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The dev server proxies `/api` to the backend on port 8000.

First visit shows the Welcome screen. **Get started** takes you to an empty dashboard;
**Explore demo** loads two weeks of synthetic expenses so you can see the dashboard and Money
Mirror immediately.

### 3. Optional: turn on Sarvam AI

1. Create an API key at <https://dashboard.sarvam.ai> → API keys.
2. Put it in `backend/.env`:

   ```env
   SARVAM_API_KEY=sk_...
   SARVAM_CHAT_MODEL=sarvam-105b
   SARVAM_STT_MODEL=saaras:v4
   ```

3. Restart the backend. The sidebar pill changes from “Offline parser” to “Sarvam AI ·
   sarvam-105b”, and Settings → AI status shows the models in use.

Without a key everything still works: the offline rule parser reads sentences like
“₹50 on breakfast, ₹30 on bus fare and ₹60 on snacks”. Voice recording shows a clear message
asking for the key.

Models and endpoints used (checked against the Sarvam docs in December 2026):

| Purpose | Endpoint | Model |
| --- | --- | --- |
| Parse a sentence | `POST https://api.sarvam.ai/v2/chat/completions` | `sarvam-105b` |
| Voice → text (≤ 30 s clip) | `POST https://api.sarvam.ai/speech-to-text` | `saaras:v4` |

Both are called from the backend only, with the `api-subscription-key` header.

### Production-style preview (single command per side)

```bash
cd backend  && uvicorn app.main:app --port 8000
cd frontend && npm run build && npm run preview   # http://localhost:4173, /api proxied to 8000
```

---

## Deploy free in one service (Render / Docker)

One URL serves both the app and the API. Full guide: [docs/DEPLOY.md](docs/DEPLOY.md).

**Render (free):** push to GitHub → <https://dashboard.render.com> → **New → Blueprint** → pick
this repo. `render.yaml` creates a free Docker web service (health check `/api/health`) and
asks for `SARVAM_API_KEY` (optional). You get `https://budget-buddy.onrender.com`.

The free instance sleeps after 15 minutes idle (about a minute to wake) and its filesystem is
ephemeral, so the SQLite file resets on restart/redeploy — visitors click **Explore demo** to
load sample data. To keep records: Starter instance ($7/mo) + a disk at `/data` and
`DATABASE_PATH=/data/budget_buddy.db` (lines are in `render.yaml`).

**Docker anywhere:**

```bash
docker build -t budget-buddy .
docker run -p 8000:8000 -e SARVAM_API_KEY=sk_... budget-buddy   # http://localhost:8000
```

**Locally, single service:** `cd frontend && npm run build`, then
`cd backend && uvicorn app.main:app --port 8000` → <http://localhost:8000> serves the app and
the API (health reports `"frontend":"bundled"`).

**Vercel** can host only the React build (it cannot run FastAPI + SQLite — no persistent disk).
If you want a Vercel URL, deploy the backend on Render and follow the split steps in
`docs/DEPLOY.md` (`VITE_API_URL` + `CORS_ORIGINS`); `frontend/vercel.json` adds the SPA rewrite.

---

## Share a live link (GitHub Codespaces — no cost)

The repo ships a dev container and a start script, so the whole app can run in a GitHub Codespace
and be opened from a public URL — no laptop left on, no paid host.

1. Push the repo to GitHub (see `.gitignore` — never commit `backend/.env` or `backend/data/`).
2. Repo page → **Code → Codespaces → Create codespace on main**. The first start runs
   `.devcontainer/setup.sh`: it creates `backend/.venv`, installs the Python requirements and the
   npm packages (about a minute).
3. In the Codespace terminal, start everything:

   ```bash
   bash start-codespace.sh
   ```

   Backend on :8000, Vite dev server on :5173, `/api` proxied inside the same codespace.
4. Open the **Ports** tab. The 5173 row (“Budget Buddy app”) is already public — copy its URL
   (`https://<codespace-name>-5173.app.github.dev`) and share it. Port 8000 stays private.
5. The link works while the codespace is running. It stops after 30 minutes of inactivity by
   default; restart it at <https://github.com/codespaces> and the same URL comes back.

Notes:

- A personal GitHub account includes **120 core-hours and 15 GB of Codespaces storage per month**
  (60 hours on the default 2-core machine). Stop the codespace when you are done.
- Vite allows `*.app.github.dev` hostnames (`frontend/vite.config.js`), and the dev container
  marks port 5173 as public — both are needed for the URL to load.
- To enable Sarvam AI in a codespace, add a Codespaces secret named `SARVAM_API_KEY`
  (Settings → Codespaces → Secrets) and export it in the terminal before starting:
  `export SARVAM_API_KEY=...`. Without it the offline parser is used.
- No codespace? `bash .devcontainer/setup.sh && bash start-codespace.sh` does the same thing on
  your own machine.

---

## API reference

All endpoints are under `/api`. Errors return `{"detail": "readable message"}`.

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/api/health` | Status + which AI mode is active |
| GET | `/api/categories` | The 8 default categories |
| GET | `/api/transactions` | List with `start_date`, `end_date`, `category`, `search`, `limit`, `offset` |
| POST | `/api/transactions` | Create one (`description`, `amount`, `category`, optional `occurred_on`) |
| POST | `/api/transactions/bulk` | Create several, all-or-nothing (`items`, `source`) |
| GET | `/api/transactions/{id}` | Read one |
| PATCH | `/api/transactions/{id}` | Update any of description / amount / category / occurred_on |
| DELETE | `/api/transactions/{id}` | Delete one |
| DELETE | `/api/transactions` | Clear all (frontend asks for confirmation first) |
| GET | `/api/analytics/summary?days=14` | Totals, week comparison, category split, daily series, recent |
| GET | `/api/analytics/insights` | Money Mirror insights with evidence records |
| GET | `/api/analytics/reflection` | Weekly reflection: most frequent category, biggest change, repeated, positive, opportunity |
| POST | `/api/analytics/whatif` | `{category, change_per_week, weeks}` → hypothetical totals + disclaimer |
| GET | `/api/goals` | List savings goals (achieved ones last) |
| POST | `/api/goals` | Create a goal (`name`, `target`, optional `target_date`) |
| PATCH | `/api/goals/{id}` | Edit name / target / target_date |
| POST | `/api/goals/{id}/contribute` | Add `amount` to the saved progress |
| DELETE | `/api/goals/{id}` | Delete a goal |
| GET | `/api/budgets` | Plan vs Reality for this month: planned, spent, remaining, status, unplanned categories |
| PUT | `/api/budgets/{category}` | Set or replace the monthly plan for a category |
| DELETE | `/api/budgets/{category}` | Remove a plan |
| POST | `/api/ai/parse` | `{text, provider}` → `{items, unclear, source, model, notice}` |
| POST | `/api/ai/transcribe` | `multipart file` + `language_code` (`en-IN`, `te-IN`, or `unknown` to auto-detect) → `{transcript, language_code, model}` |
| POST | `/api/ai/explain` | `{title, detail, why_it_matters, metric, language}` → `{explanation, source, model, notice}` — Sarvam-105B rephrases an insight |
| POST | `/api/ai/translate` | `{texts[], target_language}` → `{translations[], source, model}` — Mayura, cached in SQLite |
| POST | `/api/ai/speak` | `{text, language_code}` → MP3 audio — Bulbul |
| POST | `/api/demo/seed` | Insert synthetic demo data (only when the database is empty) |

Validation rules: amount > 0 and ≤ ₹1 crore, stored as integer paise; description 1–120 chars;
category must be one of the eight (case-insensitive); `occurred_on` defaults to today in
`APP_TIMEZONE` and cannot be in the future.

---

## How the insights work

All in `backend/app/analytics/`:

- **Totals** — today, last 7 days (“this week”), calendar month to date, all time.
- **Week comparison** — last 7 days vs the 7 days before; per-category change; biggest increase
  becomes a *Change this week* insight with the transactions behind it.
- **Recurring expenses** — the same description recorded on 3+ distinct days this month and worth
  at least ₹100 in total → *Repeated expense* insight, with every matching record as evidence.
- **Positive note** — a category that went down, or 2+ no-spend days this week, or spending spread
  across 3+ categories.
- **Limited data** — fewer than 3 records anywhere → `limited_data: true` and the UI says so.
- **Empty** — no records → one gentle “nothing to reflect on yet” card.

Each insight has: what happened (title), the numbers (detail), why it might matter, and the
supporting transactions.

**Plan vs Reality** (`analytics/planning.py`) — one monthly plan per category, compared with the
calendar month so far: `planned`, `spent`, `remaining`, `share`, and a status of `on_track`
(under 80% used), `near` (80–100%) or `over` (above the plan). Categories with spending but no
plan are listed separately.

**What-If Simulator** (`analytics/whatif.py`) — takes a category, a weekly change (positive =
spend more, negative = spend less) and a number of weeks (1–52). The baseline is your average
weekly spending over the last up to 28 days (or since your first record, if newer); the result is
`baseline + change` per week × weeks. It never goes below ₹0, and every response carries the
disclaimer “hypothetical calculation, not a prediction or a guaranteed saving”.

**Weekly Reflection** (`analytics/reflection.py`) — the five blueprint sections in one page:
most frequent category this week (by number of records, with evidence), biggest change vs last
week, repeated expenses worth reviewing, one positive observation, and one practical
opportunity. The opportunity is picked in this order: a plan that is already over → a small
weekly limit on the top repeated expense (links to What-If) → a category taking 40%+ of the week
(links to Plan) → “set a plan for your biggest category”.

**Savings Goals** (`routes/goals.py`) — a manual tracker: name, target, optional target date,
saved amount (you add to it), remaining, progress %. No bank connection, no interest.

---

## Sarvam AI products — the engine of the app

Four Sarvam products run behind the backend (the API key never reaches the browser):

| Product | Model | Endpoint | Used for | Without a key |
| --- | --- | --- | --- | --- |
| Sarvam-105B | `sarvam-105b` | `POST /api/ai/parse`, `POST /api/ai/explain` | Turns a sentence into expenses; rephrases a calculated insight in friendlier words | Offline rule parser; the calculated wording is shown |
| Saaras | `saaras:v4` | `POST /api/ai/transcribe` | English / Telugu voice → text | Voice button explains what is missing |
| Mayura | `mayura:v1` | `POST /api/ai/translate` | Telugu interface text (nav, labels, insight sentences) | Labels stay Telugu (built-in dictionary), insight text stays English |
| Bulbul | `bulbul:v3` | `POST /api/ai/speak` | “Listen to your reflection” — reads the Weekly reflection aloud (MP3) | Listen button explains what is missing |

**How “Explain with Sarvam” stays honest:** the model receives only the calculated facts and is told
not to add numbers. The backend then checks every number in its reply against the facts — if a
number is not in the records, the reply is rejected and the calculated wording is shown with a
notice. So an AI sentence can never invent a figure.

**Telugu interface:** Settings → Language → English / తెలుగు. Static labels come from
`frontend/src/i18n.jsx`; the dynamic insight sentences are translated at runtime by Mayura
(cached in the `translations` table so the same sentence is only sent once). The “Powered by
Sarvam” strip in the sidebar shows which products are active.

---

## Testing

```bash
cd backend
python -m pytest -q        # 100 tests
```

Covers: validation and error messages, CRUD, bulk atomicity, filters/pagination/wildcard search,
summary maths, week comparison, recurring detection with evidence, limited-data and empty states,
offline parser variations (English and Telugu), provider fallback notice, voice-without-key
message, transcribe language handling (en-IN / te-IN / unknown / unsupported), demo seeding,
goals (create / contribute / achieve / edit / delete), plan vs reality (status thresholds,
upsert, month boundaries, unplanned categories), what-if arithmetic (baseline, category filter,
cap at zero, validation) and the weekly reflection (all five sections, opportunity ordering).

Frontend build check: `cd frontend && npm run build`.

---

## Privacy and security

- No bank credentials, card numbers or payment details are ever requested.
- `SARVAM_API_KEY` lives only in `backend/.env` (git-ignored) and is used only by the backend.
- With AI parsing on, only the sentence you type is sent to Sarvam. Your transaction history,
  totals and insights never leave the machine.
- Demo data is synthetic. `/api/demo/seed` refuses to run when real records exist.
- Delete one expense, or clear everything, from the UI — with confirmation.
- This is a single-user local build. Before any public multi-user release it needs sign-in,
  per-user access control, HTTPS and deployment hardening.

---

## Roadmap (remaining)

- **Phase 6 — Experience:** Telugu interface, Ask Buddy (answers computed by the backend,
  explained by AI), accessibility pass, saved weekly reflection snapshots.
- **Phase 7 — Submission:** deploy frontend + backend, environment configuration, demo recording.

## License

MIT — see [LICENSE](LICENSE).
