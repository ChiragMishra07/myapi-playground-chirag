# Me-API Playground — Avishi Semwal

A tiny full‑stack app that stores my profile in MySQL and exposes a small API with a minimal frontend to browse it.

**Live URLs & Repo**  
- (fill after deploy) Backend/API: `https://<your-host>/` (serves UI + API)
- Repo: (public GitHub URL)

**Resume:** (link to your resume PDF/Drive)

---

## Features (Acceptance Criteria ✅)

- `GET /health` → returns `{"status":"ok"}` with HTTP 200.
- CRUD for profile; read lists for projects & work.
- Query endpoints:  
  - `GET /projects?skill=python` (case-insensitive)
  - `GET /skills/top`
  - `GET /search?q=...`
  - `GET /links`
- Minimal UI (plain HTML) to: view profile, list projects, filter by skill, view work, and search across everything.
- CORS enabled (defaults to `*`).
- MySQL database with schema + seed using my real data.

---

## Architecture

- **Backend:** FastAPI + SQLAlchemy + MySQL Connector  
  Serves API and also the static frontend (Single deployable).
- **DB:** MySQL 8.x  
  Tables: `profile`, `projects`, `work` (schema in `db/schema.sql`).
- **Frontend:** Plain HTML + CSS + JS (fetch API).

```
┌─────────┐      fetch       ┌─────────────┐     SQL     ┌───────────┐
│ Browser │ ───────────────▶ │  FastAPI    │ ───────────▶│  MySQL 8  │
└─────────┘     static       │ (serves UI) │             └───────────┘
                             └─────────────┘
```

---

## Endpoints

- `GET /health` — liveness.
- `GET /profile` — primary profile (first row).
- `POST /profile` — create profile (optional basic auth hook left simple).
- `PUT /profile/{id}` — update profile.
- `GET /projects?skill=<skill>` — filter by skill (CSV column; case-insensitive LIKE).
- `GET /work` — list work experiences.
- `GET /links` — quick view of links JSON.
- `GET /skills/top?limit=10` — naive top skills counter.
- `GET /search?q=...` — searches across profile/projects/work.

---

## Local Setup (no Docker)

**Prereqs:** Python 3.11+, MySQL 8+

1. Create DB and tables:
   ```bash
   mysql -u root -p < db/schema.sql
   ```

2. Create venv & install deps:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   pip install -r backend/requirements.txt
   ```

3. Export env (or copy `.env.example` to `.env`):
   ```bash
   export DB_HOST=localhost
   export DB_USER=root
   export DB_PASSWORD=password
   export DB_NAME=me_api_db
   export CORS_ORIGINS=*
   ```

4. Seed data:
   ```bash
   python db/seed.py
   ```

5. Run API:
   ```bash
   uvicorn backend.app.main:app --reload --port 8000
   ```

6. Open UI: http://localhost:8000

---

## Docker Compose (local or prod‑ish)

**Prereqs:** Docker + Docker Compose

```bash
cp .env.example .env  # adjust passwords if needed
docker compose up --build
```

- MySQL available on `localhost:3306` (root/password)
- Backend + UI on `http://localhost:8000`
- DB schema auto‑applied at container start. Seed once (optional) by running inside the backend container or from host:
  ```bash
  # run seed with container env
  docker compose exec backend python /app/db/seed.py
  ```

---

## Sample Requests (curl)

```bash
# Health
curl http://localhost:8000/health

# Profile
curl http://localhost:8000/profile

# Projects (all)
curl http://localhost:8000/projects

# Projects with skill filter
curl "http://localhost:8000/projects?skill=python"

# Top skills
curl http://localhost:8000/skills/top

# Work
curl http://localhost:8000/work

# Search
curl "http://localhost:8000/search?q=har"
```

---

## Schema

See `db/schema.sql`. In short:

- **profile**(id, name, email, education, skills CSV, links JSON)
- **projects**(id, profile_id FK, title, description, links JSON, skills CSV)
- **work**(id, profile_id FK, title, company, description, start_date, end_date)

You can normalize skills if you want (not necessary for this assignment).

---

## Known Limitations

- Only single profile is supported cleanly (first row used).
- Skills are stored as CSV strings for simplicity (LIKE filter).
- Write endpoints have no auth by default (could easily add Basic Auth / API key).
- Search is naive LIKE across a few columns (OK for tiny dataset).

---

## Deploy Notes

- **Railway/Render/Fly.io:** Deploy as a single service container using the `backend/Dockerfile`, attach a managed MySQL database, and configure env vars (`DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`). The app serves UI + API on port 8000.
- **Nginx (optional):** You may put Nginx in front to terminate TLS and reverse proxy to the backend.
- **CORS:** Defaults to `*`. Lock it down to your frontend origin if you split FE/BE.
- **Healthcheck:** `GET /health` for liveness.

---

## Credits

- Built by Avishi Semwal (2025). FastAPI + MySQL + Plain HTML.
