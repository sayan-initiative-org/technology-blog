# Deployment Runbook — thesecoddraft.com

**Stack:** Cloudflare Pages (frontend) + Fly.io (FastAPI backend) + Neon (Postgres) + Cloudflare Registrar (DNS)

---

## 0. ⚠ Pre-deploy security cleanup (DO THIS FIRST)

`backend/.env` is **currently committed to git** and contains live secrets
(`SUPER_ADMIN_PASSWORD=admin1234`, `ADMIN_TOKEN`, DB URL). Treat all values in
that file as compromised.

```bash
# 1. Stop tracking it
echo "backend/.env" >> .gitignore
git rm --cached backend/.env
git commit -m "chore: untrack backend/.env (secrets must come from env)"

# 2. Rotate every secret that was in the file:
#    - SUPER_ADMIN_PASSWORD  → pick a new strong password
#    - ADMIN_TOKEN           → openssl rand -hex 32
#    - JWT_SECRET            → openssl rand -hex 48
#    - The Neon DATABASE_URL — rotate via the Neon console after onboarding

# 3. (Optional but recommended before making the repo public)
#    Scrub the secret out of git history:
#    https://github.com/newren/git-filter-repo
```

---

## 1. One-time setup

### 1.1 Cloudflare account

1. Sign up at https://dash.cloudflare.com (free).
2. Get your **Account ID** from the right sidebar of the dashboard.
3. Create an API token: `My Profile → API Tokens → Create Token → "Edit Cloudflare Pages"` template. Save it.

### 1.2 Domain — `thesecoddraft.com`

1. **Cloudflare Dashboard → Domain Registration → Register Domains.**
2. Search `thesecoddraft.com`, complete checkout (~$10.44/yr). Cloudflare auto-configures the nameservers.
3. After registration, the domain shows up in the dashboard; note the **Zone ID**.

### 1.3 Neon Postgres

1. Sign up at https://neon.tech (GitHub login).
2. Create a project: name `thesecoddraft`, region closest to Fly's `bom` (`ap-southeast-1` Singapore is closest).
3. Copy the **pooled connection string** (it ends `…-pooler.…neon.tech/neondb?sslmode=require`).
4. Convert it to async form for SQLAlchemy: replace `postgresql://` with `postgresql+asyncpg://`. Save it as `DATABASE_URL`.

### 1.4 Fly.io

1. Sign up at https://fly.io. Add a payment card (required even on free tier — they charge $0 unless you exceed the allowance).
2. Install `flyctl`: `brew install flyctl` (or see https://fly.io/docs/hands-on/install-flyctl/).
3. `flyctl auth login`.
4. Create the production app:

   ```bash
   cd backend
   flyctl apps create thesecoddraft-api --org personal
   flyctl volumes create uploads_data --region bom --size 1 --app thesecoddraft-api
   ```

5. Set production secrets (replace placeholders with real values):

   ```bash
   flyctl secrets set --app thesecoddraft-api \
     DATABASE_URL='postgresql+asyncpg://USER:PASS@HOST-pooler.region.neon.tech/neondb?sslmode=require' \
     JWT_SECRET="$(openssl rand -hex 48)" \
     ADMIN_TOKEN="$(openssl rand -hex 32)" \
     SUPER_ADMIN_EMAIL='you@example.com' \
     SUPER_ADMIN_NAME='Sayan Banerjee' \
     SUPER_ADMIN_PASSWORD='replace-with-strong-password' \
     CORS_ORIGINS='["https://thesecoddraft.com","https://www.thesecoddraft.com"]'
   ```

   **`JWT_SECRET` is critical** — without it the app generates a random secret on
   every restart and invalidates every issued token.

6. Get a Fly API token for CI:

   ```bash
   flyctl tokens create deploy --app thesecoddraft-api --expiry 8760h
   ```

   Save as the GitHub secret `FLY_API_TOKEN`.

### 1.5 GitHub Actions secrets

In `Settings → Secrets and variables → Actions`:

| Type   | Name                          | Value |
|--------|-------------------------------|-------|
| Secret | `FLY_API_TOKEN`               | from step 1.4.6 |
| Secret | `CLOUDFLARE_API_TOKEN`        | from step 1.1 |
| Secret | `CLOUDFLARE_ACCOUNT_ID`       | from step 1.1 |
| Secret | `PREVIEW_DATABASE_URL`        | a Neon **branch** URL — see Neon docs on branching |
| Secret | `PREVIEW_JWT_SECRET`          | `openssl rand -hex 48` |
| Secret | `PREVIEW_ADMIN_TOKEN`         | `openssl rand -hex 32` |
| Secret | `PREVIEW_SUPER_ADMIN_EMAIL`   | a throwaway email |
| Secret | `PREVIEW_SUPER_ADMIN_PASSWORD`| a throwaway password |
| Var    | `VITE_API_URL`                | `https://api.thesecoddraft.com/api` |

### 1.6 Cloudflare Pages project

1. Cloudflare Dashboard → **Workers & Pages → Create → Pages → Direct Upload**, project name `thesecoddraft`. Skip the first-deploy upload — CI handles it.
2. (Alternative: connect via Git. Disable the Cloudflare-side build because our GH workflow does the build and uses `wrangler pages deploy`.)

### 1.7 DNS records (Cloudflare → DNS → Records)

| Type  | Name    | Target                              | Proxy |
|-------|---------|-------------------------------------|-------|
| CNAME | `@`     | `thesecoddraft.pages.dev`           | ✅ Proxied |
| CNAME | `www`   | `thesecoddraft.pages.dev`           | ✅ Proxied |
| CNAME | `api`   | `thesecoddraft-api.fly.dev`         | ❌ DNS only |

In Cloudflare Pages → custom domains → add `thesecoddraft.com` and `www.thesecoddraft.com`.

For the API subdomain, issue a Fly cert:

```bash
flyctl certs add api.thesecoddraft.com --app thesecoddraft-api
```

Wait until both checks turn green (~2 min).

### 1.8 First deploy

```bash
# Backend (kicks off the GH workflow on push to main, OR manual:)
cd backend && flyctl deploy --remote-only

# Frontend (also CI on push to main, OR manual:)
cd frontend && npm ci && npm run build
npx wrangler pages deploy dist --project-name=thesecoddraft --branch=main
```

Smoke tests:

- `curl https://api.thesecoddraft.com/health` → `{"status":"ok"}`
- Visit `https://thesecoddraft.com` → home page loads, network panel shows API calls hitting the api subdomain.

---

## 2. Day-2 ops

### Tail logs

```bash
flyctl logs --app thesecoddraft-api
```

### Restart the machine

```bash
flyctl machine restart --app thesecoddraft-api
```

### List recent releases

```bash
flyctl releases --app thesecoddraft-api
```

### Rollback

```bash
flyctl releases rollback <VERSION> --app thesecoddraft-api
```

### Connect to the DB

Use Neon's web SQL console, or `psql` with the connection string. Avoid running ad-hoc DDL — use Alembic migrations.

### Inspect the upload volume

```bash
flyctl ssh console --app thesecoddraft-api -C "ls -la /data/uploads"
```

The daily cron sweeps files older than 30 days — see `backend/scripts/sweep_old_uploads.py`.

---

## 3. Tipping points to watch

| Resource                       | Free-tier ceiling             | Action when crossed |
|--------------------------------|-------------------------------|----------------------|
| Neon compute hours             | ~191 hrs/month                | Upgrade to Launch (~$19/mo) or aggressively edge-cache `/api/articles/*` |
| Fly.io free machine allowance  | 3 shared-cpu-1x machines      | Stay within: 1 prod + max 2 concurrent PR previews |
| Cloudflare Pages builds        | 500 builds/month              | Reduce CI noise; combine paths in workflow triggers |
| Fly volume                     | 1 GB                          | Resize: `flyctl volumes extend <id> --size 3` (paid per GB) |
| GitHub Actions minutes         | 2000 min/month (private repo) | Public repo = unlimited; or move backend tests to a self-hosted runner |

---

## 4. Required environment / secrets reference

**Fly.io (production):**

| Name                  | Required | Notes |
|-----------------------|----------|-------|
| `DATABASE_URL`        | ✅ | Neon pooled URL, `postgresql+asyncpg://…` |
| `JWT_SECRET`          | ✅ | 96-char hex; tokens invalidate on change |
| `ADMIN_TOKEN`         | ✅ | Legacy admin shim — set to a long random value |
| `SUPER_ADMIN_EMAIL`   | ✅ | Seeds the super-admin on first boot |
| `SUPER_ADMIN_NAME`    | ✅ | Display name |
| `SUPER_ADMIN_PASSWORD`| ✅ | Used only on first boot — change via UI immediately after |
| `CORS_ORIGINS`        | ✅ | JSON list, e.g. `["https://thesecoddraft.com"]` |
| `UPLOADS_DIR`         | (set in `fly.toml`) | `/data/uploads` |

**Cloudflare Pages (production env vars):**

| Name           | Required | Notes |
|----------------|----------|-------|
| `VITE_API_URL` | ✅ | `https://api.thesecoddraft.com/api` |

---

## 5. Cost ceiling at this scale

Baseline ~**$2.45/month** (dominated by the .com domain at ~$0.87/mo and Fly compute at ~$1.42/mo for ~5 hrs/day actual run-time with auto-stop).

5x traffic ≈ **$3.90/mo**. 50x traffic = **$6–$31/mo** depending on whether Neon's compute-hour cap is crossed. See `docs/cost/` for the live projection.

---

## 6. Known gaps / follow-ups

- [ ] `backend/.env` removal from git history (post-public-launch concern)
- [ ] Edge-cache `GET /api/articles/*` on Cloudflare to defer the Neon tipping point — implement when read traffic > 5k/day
- [ ] Sentry or BetterStack integration once errors become non-trivial
- [ ] Email sending (Resend free tier) when contributor approval emails become a feature
