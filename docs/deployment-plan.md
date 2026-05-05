# Deployment Plan — Technology Blog Portal

**Date:** 2026-05-06  
**Stack:** React (Vite/TypeScript) + FastAPI + PostgreSQL  
**Target:** Free-tier, production-reliable, custom domain

---

## Architecture Overview

```
[Custom Domain via Cloudflare DNS]
        │
        ├── frontend.yourdomain.com → Vercel (React/Vite static)
        └── api.yourdomain.com     → Render (FastAPI)
                                          │
                                    ┌─────┴──────┐
                                  Neon DB      Cloudflare R2
                                (PostgreSQL)   (File Uploads)
```

---

## Component Decisions

| Component | Service | Tier | Notes |
|---|---|---|---|
| Frontend | **Vercel** | Free | 100 GB bandwidth/mo, custom domain + SSL |
| Backend | **Render** | Free | 750 hrs/mo, auto-sleep after 15 min idle |
| Database | **Neon** | Free | 0.5 GB, never deletes data, pauses on idle |
| File Storage | **Cloudflare R2** | Free | 10 GB, 1M ops/mo, zero egress fees |
| DNS + CDN | **Cloudflare** | Free | Pairs naturally with R2 |
| CI/CD | **GitHub Actions** | Free | 2000 min/mo on private repos |

**Estimated monthly cost: $0**  
**First paid dollar triggers:** Render auto-sleep removed ($7/mo) if consistent traffic requires always-on backend.

---

## Why This Shape

- **Vercel** is the gold standard for Vite/React static deploys — custom domain + SSL in under 2 minutes, zero config needed.
- **Render free backend** is reliable for a personal portfolio with bursty traffic. Auto-sleep (15 min idle) is acceptable since the blog doesn't serve real-time concurrent users 24/7.
- **Neon** is the only free Postgres that never deletes data — it pauses on inactivity but wakes in ~1 second on first request. Rules out Render free Postgres (deletes after 90 days) and Supabase (pauses after 1 week inactivity).
- **Cloudflare R2** replaces the local `/data/uploads` filesystem volume. Files survive every redeploy, zero egress cost, S3-compatible API.

---

## Required Code Changes Before Deploy

### 1. Backend: Migrate file uploads from local disk to R2

The current backend stores uploads at `/data/uploads` (local filesystem). This will not survive Render redeploys.

**Change needed:** Replace local file writes with R2 uploads via the S3-compatible API using `boto3` or `httpx`.

```python
# Install: boto3 or httpx
# Env vars needed:
# R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET_NAME
```

### 2. Backend: Improve Dockerfile (multi-stage)

Current Dockerfile is single-stage and ships dev dependencies. Replace with:
- Build stage: install deps
- Runtime stage: `python:3.11-slim`, non-root user, no dev deps
- Add `/health` and `/ready` endpoints if not present

### 3. Backend: Add health check endpoint

Required by Render for zero-downtime deploys:

```python
@app.get("/health")
async def health():
    return {"status": "ok"}
```

### 4. Environment Variables

**Render (backend):**
```
DATABASE_URL=postgresql+asyncpg://<neon-connection-string>
SECRET_KEY=<generate-with-openssl-rand-hex-32>
R2_ACCOUNT_ID=
R2_ACCESS_KEY_ID=
R2_SECRET_ACCESS_KEY=
R2_BUCKET_NAME=
ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
```

**Vercel (frontend):**
```
VITE_API_BASE_URL=https://api.yourdomain.com
```

---

## Deployment Steps

### Step 1 — Accounts to create
- [ ] [Vercel](https://vercel.com) — connect GitHub repo
- [ ] [Render](https://render.com) — connect GitHub repo
- [ ] [Neon](https://neon.tech) — create a project, copy connection string
- [ ] [Cloudflare](https://cloudflare.com) — add domain, enable R2, create bucket

### Step 2 — Database
1. Create Neon project → copy `DATABASE_URL` (asyncpg format)
2. On first Render deploy, Alembic runs migrations automatically (already wired in `main.py`)

### Step 3 — Backend (Render)
1. New Web Service → connect repo → set root directory to `backend/`
2. Build command: `pip install .`
3. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Add all env vars from the list above
5. Set health check path to `/health`

### Step 4 — Frontend (Vercel)
1. Import repo → set root directory to `frontend/`
2. Framework: Vite (auto-detected)
3. Add `VITE_API_BASE_URL` env var pointing to your Render backend URL
4. Add custom domain in Vercel dashboard

### Step 5 — DNS (Cloudflare)
1. Point domain nameservers to Cloudflare
2. Add CNAME: `www` → Vercel-provided hostname
3. Add CNAME: `api` → Render-provided hostname
4. Enable proxying (orange cloud) for DDoS protection

### Step 6 — CI/CD (GitHub Actions)
- Vercel: auto-deploys on push to `main` (built-in)
- Render: auto-deploys on push to `main` (built-in)
- Add a GitHub Actions workflow for running backend tests before deploy

---

## File Generation (Next Steps)

The following config files still need to be generated:

| File | Purpose |
|---|---|
| `backend/Dockerfile` | Multi-stage, non-root, production-ready |
| `render.yaml` | Render service + env var declarations |
| `vercel.json` | Vercel routing config (SPA fallback) |
| `.github/workflows/deploy.yml` | CI: test → build → deploy gate |

Run `/devops-engineer` and confirm the shape to generate these files via `deployment-config-writer`.

---

## Cost Sensitivity

| Scenario | Monthly Cost |
|---|---|
| Personal blog, low traffic (current) | **$0** |
| Always-on backend (no auto-sleep) | **$7/mo** (Render starter) |
| >0.5 GB database | **$0** → Neon paid ($19/mo) or migrate to Supabase free (1 GB) |
| >10 GB uploads | **$0** → R2 paid ($0.015/GB beyond 10 GB) |
| High frontend traffic (>100 GB/mo) | **$0** → Vercel pro ($20/mo) or migrate to Cloudflare Pages (free, higher limits) |

---

## Rollback Strategy

- **Frontend:** Vercel keeps all deployment history — instant rollback from dashboard
- **Backend:** Render keeps previous deploys — one-click rollback from dashboard
- **Database:** Neon supports branching — create a branch before risky migrations
