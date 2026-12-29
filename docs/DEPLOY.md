# Deploying Budget Buddy (free)

Budget Buddy is one service: the FastAPI app serves the API **and** the built React app
(`frontend/dist`), with SQLite for storage. That means one URL, one deploy.

| Where | Cost | Good for | Data survives restart? |
| --- | --- | --- | --- |
| **Render — free web service (Docker)** | $0 | a real link anyone can open | No — resets on restart/redeploy |
| Render — Starter + disk | $7/mo + $0.25/GB | a link that keeps records | Yes (`DATABASE_PATH=/data/budget_buddy.db`) |
| Railway | $5 trial, then $0 plan with $1/mo credit + 0.5 GB volume | same, cheaper to keep data | Yes, with a volume |
| GitHub Codespaces | free quota (120 core-h/mo) | showing someone right now | While the codespace runs |
| Vercel | $0 | **frontend only** — it cannot run this backend | — |

> **Why not Vercel for the whole app?** Vercel runs serverless functions with a read-only,
> ephemeral filesystem, so the SQLite file can't live there. Vercel can host the React build
> (`frontend/`) if you point `VITE_API_URL` at a backend hosted elsewhere (Render) and add the
> Vercel domain to `CORS_ORIGINS` on that backend. Two services, two dashboards — the single
> Render service below is simpler and is what this repo is set up for.

---

## Option 1 — Render, free, from the repo (recommended)

1. Push the project to GitHub (see `SETUP_GUIDE.md` §11).
2. On <https://dashboard.render.com> → **New → Blueprint** → pick the repo. Render reads
   `render.yaml` and creates the service:
   - runtime: Docker, `Dockerfile` at the repo root
   - plan: free, region: singapore, health check: `/api/health`
3. When it asks for `SARVAM_API_KEY`, either paste your key (voice + Sarvam parsing) or leave it
   empty (offline parser works, voice shows a message).
4. Wait for the build (it runs `npm ci && npm run build`, then installs the Python requirements).
   You get `https://budget-buddy.onrender.com` (the exact name is shown on the service page).

Or without the blueprint: **New → Web Service** → connect the repo → Language **Docker** →
Instance type **Free** → Health check path `/api/health` → add the env vars → Create.

What to expect on the free plan:

- The service sleeps after 15 minutes without traffic; the next visitor waits about a minute
  while it wakes.
- The filesystem is ephemeral: the SQLite file resets on every restart or redeploy. Visitors can
  click **Explore demo** on the welcome screen to load the sample data again.
- To keep real records: change the instance to **Starter** ($7/mo), add a disk mounted at `/data`
  ($0.25/GB/mo), and set `DATABASE_PATH=/data/budget_buddy.db` (the commented block in
  `render.yaml` shows the exact lines).

Every push to `main` redeploys automatically (`autoDeploy: true`).

## Option 2 — Railway

1. <https://railway.com> → **New Project → Deploy from GitHub repo** → pick the repo. Railway
   detects the `Dockerfile`.
2. Settings → **Volumes** → add a volume mounted at `/data`.
3. Variables: `DATABASE_PATH=/data/budget_buddy.db`, `APP_TIMEZONE=Asia/Kolkata`, and optionally
   `SARVAM_API_KEY`.
4. Settings → Networking → **Generate Domain** — that URL is your link.

Railway gives $5 of trial credit, then a free plan with $1/month of resource credit and a 0.5 GB
volume — enough for a small personal project.

## Option 3 — Docker anywhere (VPS, your PC, another PaaS)

```bash
docker build -t budget-buddy .
docker run -p 8000:8000 -e SARVAM_API_KEY=sk_... -v budgetbuddy_data:/data \
  -e DATABASE_PATH=/data/budget_buddy.db budget-buddy
# open http://localhost:8000
```

The image has two stages: Node builds `frontend/dist`, then Python serves the API and that build.
`$PORT` is honoured (`-p 8080:8080 -e PORT=8080`), so the same image runs on Render, Railway,
Fly.io, Koyeb or a VPS.

## Option 4 — Vercel for the frontend + a backend elsewhere

Only if you want a Vercel URL:

1. Deploy the backend (Render, Option 1) and note its URL, e.g. `https://budget-buddy.onrender.com`.
2. On Render, add env `CORS_ORIGINS=https://your-app.vercel.app`.
3. Vercel → **Add New → Project** → root directory `frontend`, framework **Vite**, build command
   `npm run build`, output `dist`. Add env `VITE_API_URL=https://budget-buddy.onrender.com/api`
   (the frontend then calls the backend directly).
4. Deploy. `vercel.json` in the repo adds the SPA rewrite so `/goals` etc. work on refresh.

---

## Environment variables

| Variable | Needed | Value |
| --- | --- | --- |
| `SARVAM_API_KEY` | optional | your key — enables Sarvam-105B parsing + explanations, Saaras voice, Mayura Telugu translation and Bulbul read-aloud |
| `SARVAM_CHAT_MODEL` | optional | `sarvam-105b` (default) |
| `SARVAM_STT_MODEL` | optional | `saaras:v4` (default) |
| `SARVAM_TRANSLATE_MODEL` | optional | `mayura:v1` (default) |
| `SARVAM_TTS_MODEL` | optional | `bulbul:v3` (default); `SARVAM_TTS_SPEAKER` picks a voice |
| `APP_TIMEZONE` | optional | `Asia/Kolkata` (default) |
| `DATABASE_PATH` | with a disk | `/data/budget_buddy.db` |
| `CORS_ORIGINS` | only for the split Vercel setup | comma-separated origins |
| `PORT` | set by the host | the host passes it; the Dockerfile uses it |
| `FRONTEND_DIST` | optional | where the built app lives (default `frontend/dist`) |

Never commit `backend/.env` or put the key in the repo — use the host's environment variables.

## After deploying — 2-minute check

1. `https://<your-app>/api/health` → `{"status":"ok","version":"0.6.0","frontend":"bundled",...}`
2. Open `https://<your-app>/` → welcome screen → **Explore demo** → dashboard shows data.
3. Refresh on `https://<your-app>/goals` → still loads (SPA fallback works).
4. Add an expense: `I spent ₹50 on breakfast, ₹30 on bus fare and ₹60 on snacks.` → 3 rows.
5. If a Sarvam key is set: pick **తెలుగు** under Voice language, record
   “నేను టిఫిన్ కి యాభై రూపాయలు ఖర్చు పెట్టాను” → transcript appears → confirm the row.
6. Share the URL.
