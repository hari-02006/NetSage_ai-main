# NetSage AI

> Evidence-first AI troubleshooting for Cisco Packet Tracer lab networks.

NetSage AI pairs deterministic Python network checks with LLM reasoning to diagnose Cisco Packet Tracer lab faults — every claim traced to real `show`-command evidence, every fix reviewed and approved by you before anything changes.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-3ECF8E?logo=supabase&logoColor=white)

> **NetSage AI is an independent project built for Cisco Packet Tracer lab environments. It is not affiliated with, endorsed by, or sponsored by Cisco Systems, Inc.**

<!-- No license or CI badge is shown — this repo has no LICENSE file and no CI
     pipeline yet. Drop a screenshot of a diagnosis screen in here:
![Diagnosis screen](docs/screenshot-diagnosis.png)

and put a short walkthrough video link here:
[Demo video]()
-->

## What it does

You open a case and answer a three-question evidence chat: **symptom → topology note → show output**. The chat only collects evidence; once all three answers are in, the backend runs six deterministic Python rule checks *and* an LLM diagnosis in parallel — retrieving similar cases from a bundled reference library — then compares the two verdicts. Every diagnosis lands on the case screen and still needs your decision: **accept, edit, or reject**. Edits and rejections are logged with your reasoning, and a verified fix closes the case out.

> "AI assists troubleshooting. The human remains responsible for the final network decision."
>
> — shown on the app's About page

No fix is ever applied automatically and no command is ever executed on your behalf. When the AI and the Python rule engine disagree, the UI surfaces **Evidence Conflict — Human Review Required** rather than picking a winner.

## What's on a diagnosis

Rendered on the case screen for every run:

- root cause with **confidence** and its reasoning
- OSI layer + issue concept
- the **evidence list** behind the claim (what was observed vs. inferred)
- **missing evidence** the diagnosis says it still needs
- **next-best-command** — the single most useful `show` command, with why
- **fix steps** and **verification steps**
- **alternative causes**
- a safety note, plus the conflict banner when applicable

## Key features

- **Dual-engine analysis** — six deterministic Python rules (`duplicate_ip`, `subnet_mask`, `gateway_mismatch`, `interface_down`, `missing_vlan`, `missing_route`) run side-by-side with the LLM, and both verdicts are shown together.
- **Evidence traceability** — the backend instructs the model to reason only from supplied evidence, mark anything else `observed` / `inferred` / `unknown`, and never invent CLI output.
- **Next-best-command** — when evidence is insufficient the model lowers confidence and asks for one more `show` command instead of guessing.
- **Conflict detection** — Python ≠ AI is flagged **Evidence Conflict — Human Review Required**, never auto-resolved.
- **Human-in-the-loop review** — accept / edit / reject with a written comment; edits and rejections are stored with your reasoning.
- **Verification loop** — a fix isn't closed until a verification result is recorded.
- **Case timeline & dashboard** — each case carries a replayable timeline; the dashboard rolls up diagnosis counts and per-case state.

## Tech stack

| Layer | What's actually running |
|-------|------------------------|
| Frontend | Next.js 16 · TypeScript · Tailwind CSS |
| Backend | FastAPI · Python · Pydantic |
| Database / Auth | Supabase PostgreSQL + Supabase Auth with Row Level Security (SQLite mirror + HMAC sessions when no keys are set) |
| AI | Google Gemini via the Gemini REST API (model name `gemini-3-flash-preview`), backend-only key — a deterministic `mock-deterministic` model keeps the pipeline runnable with no key, and the same mock is used if the provider call fails |

> Model-string note: Google ships new Gemini Flash versions regularly and
> deprecates preview model names, so the exact `LLM_MODEL` string should be
> revisited periodically. It is defined in one place (`backend/config.py`
> default, overridable via `LLM_MODEL` in `backend/.env`) — if Gemini requests
> start failing, check that string first.

## API

```
POST  /api/auth/signup · /api/auth/login · GET /api/auth/me · /api/auth/me/profile
GET/POST /api/cases · GET /api/cases/{id}
POST  /api/cases/{id}/diagnose · POST /api/cases/{id}/verify
POST  /api/diagnoses/{diagnosis_id}/review
POST  /api/intake/start · GET/POST /api/intake/{id}/messages
GET   /api/dashboard/summary · GET /api/dashboard/cases/{id}/timeline
POST  /api/cases/{id}/ask              (assistant, rate-limited)
GET   /api/reference                   (public read-only lab library)
```

## Project structure

```
NetSage_ai/
├── frontend/            Next.js 16 app (UI only, talks HTTP to the backend)
│   ├── app/             login, signup, profile, dashboard, cases/[id], intake/[id], about, home
│   ├── components/      Nav, Card, EvidenceChip, Chip, Footer, HomeCta, Skeleton, useAuthGate
│   └── lib/             api.ts (typed client), session.ts (token)
└── backend/             FastAPI service
    ├── main.py          app + CORS/security middleware
    ├── config.py        env-driven config; NETSAGE_ENV=production fails fast on missing vars
    ├── routes/          auth, cases, dashboard, intake, assistant
    ├── rules/           the 6 checks + conflict detection
    ├── model/           llm.py (Gemini + mock), diagnose.py, schema.py, prompt.py
    ├── db/              repo.py, supabase_client.py, local_store.py, dataset.py, setup.sql
    └── data/            cases_1.csv (40 reference cases), diagnose_prompt.md,
                         responsible_ai_log.md (generated by tests.export_log)
```

## Getting started

**Backend (port 8000).** Create the venv (same on all platforms):

```bash
cd backend
python -m venv .venv
```

| Step | Windows (PowerShell) | macOS / Linux |
|------|----------------------|---------------|
| Install dependencies | `.venv\Scripts\pip install -r requirements.txt` | `source .venv/bin/activate && pip install -r requirements.txt` |
| Create the env file | `Copy-Item .env.example .env` | `cp .env.example .env` |
| Seed the 40 reference cases | `.venv\Scripts\python -m db.dataset` | `source .venv/bin/activate && python -m db.dataset` |
| Run the server | `.venv\Scripts\uvicorn main:app --port 8000` | `source .venv/bin/activate && uvicorn main:app --port 8000` |

Add Supabase + Gemini keys to `backend/.env` to use the real stack; with no
keys set, the backend auto-runs a local SQLite mirror + the mock LLM so the
whole flow works offline.

**Frontend (port 3000).** Identical on all platforms:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000, sign in or create an account, click **+ New case**,
and answer the three-question evidence chat.

## Tests

```bash
cd backend
.venv/Scripts/python -m unittest tests.test_rules -v     # rule-engine unit tests
.venv/Scripts/python -m tests.e2e_smoke                  # API path sanity
.venv/Scripts/python -m tests.intake_steps               # intake → diagnose → review
.venv/Scripts/python -m tests.phase8_run                 # full review run
.venv/Scripts/python -m tests.export_log                 # → data/responsible_ai_log.md
```

## Deployment

**Database (one-time).** Supabase stays cloud. Run `backend/db/setup.sql` in
the Supabase SQL editor (creates the tables + RLS). Copy the project URL and
generate a service token (`Settings → Access Tokens`, `sb_secret_*` prefix)
for the env vars below.

**Backend → Render.** New → Web Service, connect this repo. Root Directory
`backend`, build command `pip install -r requirements.txt`, start command
`uvicorn main:app --host 0.0.0.0 --port $PORT`. Set `NETSAGE_ENV=production`
plus: `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `LLM_API_KEY`, `LLM_MODEL`,
`TOKEN_SECRET` (a long random string), `BACKEND_CORS_ORIGINS` (your frontend
URL). Startup **fails fast** if any are missing — it never runs half-configured.

**Frontend → Vercel.** Import the repo, framework preset Next.js, and set
`NEXT_PUBLIC_API_URL=<backend-url>/api` **at build time** (it is baked into
the bundle).

**Auth in production.** With Supabase keys set, login and signup go to
Supabase Auth — the seeded `reviewer@netsage.local` account exists **only in
local/mock mode** (it is seeded at import time only when no keys are present,
`backend/routes/auth.py`). Create accounts through `/signup`, or
`python -m db.create_user <email> <password>`. Any push to `main` re-deploys
both Render and Vercel.

## License

This repository declares **no license** — you may not reuse it elsewhere until an explicit `LICENSE` file is added. License and CI badges are intentionally absent because nothing is backing them yet.

## Contributing

Issues and questions are welcome. This is an academic project, so external code contributions aren't currently being accepted.

---

**NetSage AI is an independent project built for Cisco Packet Tracer lab environments. It is not affiliated with, endorsed by, or sponsored by Cisco Systems, Inc.**
