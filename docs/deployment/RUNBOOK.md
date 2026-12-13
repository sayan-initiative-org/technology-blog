# Deployment Runbook — techsangam.in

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

### 1.2 Domain — `techsangam.in`

1. **Cloudflare Dashboard → Domain Registration → Register Domains.**
2. Search `techsangam.in`, complete checkout. Cloudflare auto-configures the nameservers.
3. After registration, the domain shows up in the dashboard; note the **Zone ID**.

### 1.3 Neon Postgres

1. Sign up at https://neon.tech (GitHub login).
2. Create a project: name `techsangam`, region `ap-southeast-1` (Singapore), the same region as Fly's `sin`.
3. Copy the **pooled connection string** (it ends `…-pooler.…neon.tech/neondb?sslmode=require`).
4. Convert it to async form for SQLAlchemy: replace `postgresql://` with `postgresql+asyncpg://`. Save it as `DATABASE_URL`.

### 1.4 Fly.io

1. Sign up at https://fly.io. Add a payment card (required even on free tier — they charge $0 unless you exceed the allowance).
2. Install `flyctl`: `brew install flyctl` (or see https://fly.io/docs/hands-on/install-flyctl/).
3. `flyctl auth login`.
4. Create the production app:

   ```bash
   cd backend
   flyctl apps create techsangam-api --org personal
   flyctl volumes create uploads_data --region sin --size 1 --app techsangam-api
   ```

5. Set production secrets (replace placeholders with real values):

   ```bash
   flyctl secrets set --app techsangam-api \
     DATABASE_URL='postgresql+asyncpg://USER:PASS@HOST-pooler.region.neon.tech/neondb?sslmode=require' \
     JWT_SECRET="$(openssl rand -hex 48)" \
     ADMIN_TOKEN="$(openssl rand -hex 32)" \
     SUPER_ADMIN_EMAIL='you@example.com' \
     SUPER_ADMIN_NAME='Sayan Banerjee' \
     SUPER_ADMIN_PASSWORD='replace-with-strong-password' \
     CORS_ORIGINS='["https://techsangam.in","https://www.techsangam.in"]' \
     R2_ACCOUNT_ID='<cloudflare-account-id>' \
     R2_ACCESS_KEY_ID='<r2-token-access-key>' \
     R2_SECRET_ACCESS_KEY='<r2-token-secret>' \
     R2_BUCKET_NAME='blog-uploads' \
     R2_PUBLIC_URL='https://pub-XXXX.r2.dev'
   ```

   **`JWT_SECRET` is critical** — without it the app generates a random secret on
   every restart and invalidates every issued token.

   **R2 secrets** — get from Cloudflare dashboard → R2 → Manage R2 API Tokens.
   If omitted, uploads fall back to local volume (still works, but files won't
   survive a full volume wipe).

6. Get a Fly API token for CI:

   ```bash
   flyctl tokens create deploy --app techsangam-api --expiry 8760h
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
| Var    | `VITE_API_URL`                | `https://api.techsangam.in/api` |

**R2 secrets (add alongside the above):**

| Type   | Name                          | Value |
|--------|-------------------------------|-------|
| Secret | `R2_ACCOUNT_ID`               | Cloudflare Account ID |
| Secret | `R2_ACCESS_KEY_ID`            | R2 API token access key |
| Secret | `R2_SECRET_ACCESS_KEY`        | R2 API token secret |
| Secret | `R2_BUCKET_NAME`              | `blog-uploads` |
| Secret | `R2_PUBLIC_URL`               | `https://pub-XXXX.r2.dev` |

### 1.6 Cloudflare Pages project

1. Cloudflare Dashboard → **Workers & Pages → Create → Pages → Direct Upload**, project name `techsangam`. Skip the first-deploy upload — CI handles it.
2. (Alternative: connect via Git. Disable the Cloudflare-side build because our GH workflow does the build and uses `wrangler pages deploy`.)

### 1.7 DNS records (Cloudflare → DNS → Records)

| Type  | Name    | Target                              | Proxy |
|-------|---------|-------------------------------------|-------|
| CNAME | `@`     | `techsangam.pages.dev`              | ✅ Proxied |
| CNAME | `www`   | `techsangam.pages.dev`              | ✅ Proxied |
| CNAME | `api`   | `techsangam-api.fly.dev`            | ❌ DNS only |

In Cloudflare Pages → custom domains → add `techsangam.in` and `www.techsangam.in`.

For the API subdomain, issue a Fly cert:

```bash
flyctl certs add api.techsangam.in --app techsangam-api
```

Wait until both checks turn green (~2 min).

### 1.8 First deploy

```bash
# Backend (kicks off the GH workflow on push to main, OR manual:)
cd backend && flyctl deploy --remote-only

# Frontend (also CI on push to main, OR manual:)
cd frontend && npm ci && npm run build
npx wrangler pages deploy dist --project-name=techsangam --branch=main
```

Smoke tests:

- `curl https://api.techsangam.in/health` → `{"status":"ok"}`
- Visit `https://techsangam.in` → home page loads, network panel shows API calls hitting the api subdomain.

### 1.9 Super Admin Password Management — Step-by-Step Guide

The `SUPER_ADMIN_PASSWORD` is a bootstrap-only credential used to initialize the super-admin account on first deploy. **It should never be used in production after initial setup.** Here's the required workflow:

#### Step 1: Choose a strong temporary password for first deploy
```bash
# Generate a secure random password (12 chars minimum, mixed case + numbers + symbols)
# Example:
openssl rand -base64 16  # Produces: aB3cD+eFgHiJkLmNo=

# Or use a password manager to generate one like: Tz9$xKq2@mP5vBn
```

#### Step 2: Set `SUPER_ADMIN_PASSWORD` in Fly secrets before first deploy
```bash
TEMP_PASSWORD='aB3cD+eFgHiJkLmNo='  # Replace with your generated password

flyctl secrets set --app techsangam-api \
  SUPER_ADMIN_PASSWORD="$TEMP_PASSWORD"
```

#### Step 3: Deploy the app (on first boot, the super-admin account is seeded with this password)
```bash
cd backend && flyctl deploy --remote-only
```

#### Step 4: Immediately after deploy, log in and change the password via the admin UI
1. Navigate to `https://techsangam.in/login` (or `/admin/login` if applicable).
2. Use email: `you@example.com` (from `SUPER_ADMIN_EMAIL`) and password: `aB3cD+eFgHiJkLmNo=` (the one you set above).
3. Once logged in, go to **Settings → Change Password** and create a new strong password.
4. **Save the new password in a secure password manager** — do NOT commit it to any file.

#### Step 5: Rotate the secret in Fly (optional but recommended for hygiene)
After you've successfully logged in with the new password, rotate the temporary one:
```bash
# Generate a new random value (this won't be used, but changes the secret)
flyctl secrets set --app techsangam-api \
  SUPER_ADMIN_PASSWORD="$(openssl rand -base64 32)"
```
This ensures that if the git history ever leaks, the temporary password cannot be reused.

#### Step 6: Document access in your team's secure vault
- **Password Manager:** 1Password, Bitwarden, LastPass, or equivalent
- **Fields to store:**
  - Email: `you@example.com`
  - Password: the one you set in Step 4
  - URL: `https://techsangam.in`
  - Environment: Production
  - Notes: "Super admin for techsangam — access via /admin portal"

#### Recovery: If you lose the super-admin password
1. **Reset via email** (if email recovery is implemented):
   - Navigate to login page, click "Forgot password?", follow the reset email.
   
2. **Manual reset via Fly (last resort)**:
   ```bash
   # SSH into the app and manually reset the password in the database
   flyctl ssh console --app techsangam-api
   
   # Inside the console:
   python
   >>> from app.models import User
   >>> from sqlalchemy.orm import Session
   >>> # Use Alembic or direct SQL to reset; consult the backend/models/user.py for the exact approach
   ```
   
3. **Ask another super-admin** to reset it via the UI (if multiple super-admins exist).

#### Security best practices
- **Never commit `SUPER_ADMIN_PASSWORD` to git** — use Fly secrets only.
- **Rotate the password quarterly** or after any suspected compromise.
- **Use a strong, unique password** (16+ characters, mixed case, numbers, symbols).
- **Enable 2FA/MFA** on the super-admin account if the app supports it.
- **Audit login attempts** — check logs regularly for unauthorized access.
- **Limit who has access** to the password manager and Fly account.

---

## 2. Day-2 ops

### 2.1 Secrets & Environment Variables — Updating After Deploy

#### View current secrets
```bash
flyctl secrets list --app techsangam-api
```

#### Update a single secret (e.g., rotate `JWT_SECRET`)
```bash
# Generate a new JWT secret
NEW_JWT_SECRET="$(openssl rand -hex 48)"

# Set it
flyctl secrets set --app techsangam-api JWT_SECRET="$NEW_JWT_SECRET"

# This triggers an automatic machine restart (brief downtime ~10–20s)
```

#### Update multiple secrets at once
```bash
flyctl secrets set --app techsangam-api \
  JWT_SECRET="$(openssl rand -hex 48)" \
  ADMIN_TOKEN="$(openssl rand -hex 32)"

# All machines restart after updates are applied
```

#### Common secret rotations & when to do them

| Secret | Rotation frequency | Why | How |
|--------|-------------------|-----|-----|
| `JWT_SECRET` | Every 6 months OR after suspected compromise | Invalidates all issued tokens; compromised secret = all sessions hijacked | Generate with `openssl rand -hex 48`; users must re-login after rotation |
| `ADMIN_TOKEN` | Quarterly or if leaked | Legacy shim; if exposed, attackers can call privileged endpoints | Generate with `openssl rand -hex 32` |
| `SUPER_ADMIN_PASSWORD` | Quarterly OR after any unauthorized access | App-level credential; rotate independently from DB passwords | Change via `/admin` UI → Settings → Change Password (don't store in Fly after first use) |
| `DATABASE_URL` | Only if DB credentials compromised | Neon password rotation is rare; done via Neon console if needed | Copy new pooled connection string from Neon, ensure it has `+asyncpg` |
| `R2_ACCESS_KEY_ID` / `R2_SECRET_ACCESS_KEY` | Quarterly or if exposed | Cloudflare R2 credentials; rotation prevents unauthorized file access | Generate new token pair in Cloudflare dashboard → R2 → Manage API Tokens |

#### Verify secrets are applied
```bash
# Check recent releases (secret updates trigger a release)
flyctl releases --app techsangam-api

# Tail logs to confirm no errors during restart
flyctl logs --app techsangam-api
```

#### ⚠️ Important: Secret changes require user re-auth
- **JWT_SECRET rotation:** All existing sessions/tokens become invalid. Users must log in again.
- **SUPER_ADMIN_PASSWORD rotation:** Only affects future super-admin logins; existing sessions remain valid.
- **Database credential rotation:** Causes immediate app restarts; plan during low-traffic windows.

---

### 2.2 Deploying Code Changes

#### Prerequisites
- Backend changes committed and pushed to `main` branch
- All tests passing locally (`pytest backend/tests/`)
- No uncommitted changes (`git status` should be clean)

#### Option A: Automatic deployment via GitHub Actions (recommended)

1. **Push to `main`:**
   ```bash
   git add .
   git commit -m "feat: add new endpoint"
   git push origin main
   ```

2. **GitHub Actions workflow automatically:**
   - Runs backend tests
   - Builds the Docker image
   - Deploys to Fly.io via `FLY_API_TOKEN`
   - Runs frontend build & deploys to Cloudflare Pages

3. **Monitor the deployment:**
   ```bash
   # Watch Fly logs in real-time
   flyctl logs --app techsangam-api
   
   # Or check GitHub Actions: Repo → Actions → latest workflow run
   ```

4. **Verify deployment succeeded:**
   ```bash
   curl https://api.techsangam.in/health
   # Should return: {"status":"ok"}
   
   # Check current release
   flyctl releases --app techsangam-api | head -5
   ```

#### Option B: Manual deployment (for emergency patches or CI bypass)

1. **Build and deploy backend:**
   ```bash
   cd backend
   
   # Ensure .env is NOT committed; secrets come from Fly only
   flyctl deploy --remote-only
   
   # --remote-only builds on Fly's servers (faster than local build)
   ```

2. **Deploy frontend:**
   ```bash
   cd frontend
   npm ci
   npm run build
   
   npx wrangler pages deploy dist --project-name=techsangam --branch=main
   ```

3. **Smoke test:**
   ```bash
   curl https://api.techsangam.in/health
   curl https://techsangam.in/  # Check frontend loads
   ```

#### Deployment workflow diagram
```
main branch push
      ↓
GitHub Actions triggers
      ├─ Backend: pytest + docker build + flyctl deploy
      ├─ Frontend: npm build + wrangler pages deploy
      └─ Both pass? ✅ Site is live; fail? 🔴 Rollback needed
```

#### Handle deployment failures

**If the backend deploy fails:**
```bash
# Check the error
flyctl logs --app techsangam-api | tail -50

# Rollback to previous version
flyctl releases --app techsangam-api  # Find the previous release ID
flyctl releases rollback <VERSION_ID> --app techsangam-api

# Fix the code, commit, push to trigger re-deploy
git revert <bad-commit-hash>
git push origin main
```

**If the frontend deploy fails:**
```bash
# Check Cloudflare Pages build logs
# Repo → Settings → Pages → View build details

# Manual rollback (deploy from previous working commit)
git checkout <working-commit-hash>
cd frontend && npm ci && npm run build
npx wrangler pages deploy dist --project-name=techsangam --branch=main

# Or use Wrangler to revert:
# (Check Cloudflare dashboard → Pages → techsangam → Deployments → Rollback)
```

#### Database migrations during deployment

**If you added/changed schema (Alembic migrations):**

1. **Create migration:**
   ```bash
   cd backend
   alembic revision --autogenerate -m "add user_roles table"
   ```

2. **Review the generated migration file** in `backend/alembic/versions/`:
   ```python
   # Check it looks correct before deploying
   ```

3. **On deploy, migrations run automatically** (see `backend/app/main.py` startup hook).

4. **Verify migration succeeded:**
   ```bash
   # Check Neon for the new schema
   # Neon console → SQL Editor → SELECT * FROM information_schema.tables;
   
   # Or via psql
   psql "$DATABASE_URL" -c "\dt"  # List tables
   ```

#### Zero-downtime deployment best practices

- **Coordinated deploys:** Frontend and backend should work with both old and new API contracts during transition (backward-compatible changes).
- **Staged rollout (future):** Use Fly's canary deployment to test on 10% traffic before full rollout.
- **Health check:** Fly automatically restarts unhealthy machines; ensure `/health` endpoint always returns `{"status":"ok"}`.

---

### 2.3 Tail logs

```bash
flyctl logs --app techsangam-api
```

### 2.4 Restart the machine

```bash
flyctl machine restart --app techsangam-api
```

### 2.5 List recent releases

```bash
flyctl releases --app techsangam-api
```

### 2.6 Rollback

```bash
flyctl releases rollback <VERSION> --app techsangam-api
```

### 2.7 Connect to the DB

Use Neon's web SQL console, or `psql` with the connection string. Avoid running ad-hoc DDL — use Alembic migrations.

### 2.8 Inspect the upload volume

```bash
flyctl ssh console --app techsangam-api -C "ls -la /data/uploads
```

The daily cron sweeps files older than 30 days — see `backend/scripts/sweep_old_uploads.py`.

### 2.9 Frontend rebuild on publish (`GITHUB_DEPLOY_TOKEN`)

The sitemap and the prerendered article pages are built by
`.github/workflows/deploy-frontend.yml`. So that a post published from the admin
UI is crawlable without a code push, the API fires a `workflow_dispatch` for that
workflow after every publish, unpublish, approved submission, or contributor
deletion that unpublished posts (`backend/app/services/frontend_rebuild.py`).
Publishes within 60 s collapse into one dispatch (`FRONTEND_REBUILD_DEBOUNCE_SECONDS`),
and the workflow's `concurrency` group cancels an older run in favor of a newer
one. A failed dispatch is logged and never blocks the publish; the workflow also
runs daily at 02:30 UTC as a safety net.

Create a **fine-grained personal access token** (GitHub → Settings → Developer
settings → Fine-grained tokens): resource owner `sayan-initiative-org`, only the
`technology-blog` repository, permission **Actions: Read and write**, nothing
else. Then:

```bash
flyctl secrets set --app techsangam-api GITHUB_DEPLOY_TOKEN='<token>'
```

Check it works: publish something, then look for `Frontend rebuild dispatched`
in `flyctl logs --app techsangam-api` and a new "Deploy frontend" run in the
repo's Actions tab. `Frontend rebuild dispatch rejected: status=401/403` means
the token expired or lacks the Actions permission; rotate it before it expires.

Optional overrides: `GITHUB_DEPLOY_REPO`, `GITHUB_DEPLOY_WORKFLOW`, `GITHUB_DEPLOY_REF`.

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
| `CORS_ORIGINS`        | ✅ | JSON list, e.g. `["https://techsangam.in","https://www.techsangam.in"]` |
| `UPLOADS_DIR`         | (set in `fly.toml`) | `/data/uploads` |
| `R2_ACCOUNT_ID`       | ✅ | Cloudflare Account ID |
| `R2_ACCESS_KEY_ID`    | ✅ | R2 API token access key |
| `R2_SECRET_ACCESS_KEY`| ✅ | R2 API token secret |
| `R2_BUCKET_NAME`      | ✅ | `blog-uploads` |
| `R2_PUBLIC_URL`       | ✅ | Public bucket URL, e.g. `https://pub-XXXX.r2.dev` |
| `GITHUB_DEPLOY_TOKEN` | recommended | Lets the API rebuild the frontend after a publish/unpublish (see 2.9). Blank = no rebuild until the next deploy or the daily scheduled one |

**Cloudflare Pages (production env vars):**

| Name           | Required | Notes |
|----------------|----------|-------|
| `VITE_API_URL` | ✅ | `https://api.thesecoddraft.com/api` |

---

## 5. Cost ceiling at this scale

Baseline ~**$1.80–$2.10/month** breakdown:
- **`.in` domain registration:** ~$0.50–$0.70/yr (~$0.04–$0.06/mo) *(significantly cheaper than `.com`)*
- **Fly.io compute (production):** ~$1.42/mo for ~5 hrs/day actual run-time with auto-stop
- **Neon PostgreSQL (free tier):** $0 until compute hours exceed ~191 hrs/month
- **Cloudflare Pages:** $0 (free tier includes 500 builds/month)
- **Cloudflare R2 (optional uploads):** $0.015/GB stored + $0.015/GB egress

**Scaling tiers:**
- **5x traffic (~50 reads/day):** ≈ **$1.90/mo** (Fly micro still handles it, Neon remains free)
- **50x traffic (~500 reads/day):** ≈ **$3–$8/mo** (Fly may require shared-cpu-2x; Neon compute hours climb)
- **500x traffic (~5k reads/day):** ≈ **$15–$40/mo** (Fly dedicated CPU, Neon Launch plan ~$19/mo, CDN caching essential)

See `docs/cost/` for live projections with traffic assumptions.

---

## 6. Considerations: Deploying to India with `.in` domain

### Regulatory & compliance
- **RBI/MEITY guidelines:** As a tech blog hosted in India, ensure GDPR + India's Digital Personal Data Protection Bill (2023) compliance if collecting user data.
- **DNS & domain:** `.in` domains are registered via ICANN-approved registrars. Cloudflare Registrar fully supports `.in` registration and renewal.
- **Data residency:** Consider Neon's Singapore region (`ap-southeast-1`) — closest to India with low latency (~40–80ms from India). For stricter data residency, migrate to AWS RDS India (Mumbai, `ap-south-1`) at higher cost.
- **Tax/GST:** If the blog monetizes (ads, sponsorships, courses), register for GST and comply with TDS on payments.

### Performance & routing
- **Latency:** Cloudflare Pages + Fly.io (Singapore region: `sin`, co-located with Neon Singapore) gives good latency from India (~50–80ms); Fly retired `bom` (Mumbai) for new machines.
- **CDN caching:** Cloudflare free tier caches HTML by default. Aggressive caching of `/api/articles/*` via Cloudflare Workers can extend before Neon tipping point.
- **India-specific edge:** Cloudflare's India PoPs are available; enable "Auto Min TLS" and HTTP/3 for best performance.

### Localization
- **Language & content:** Blog content in English + Hindi (if applicable). Use `Accept-Language` header to serve variants.
- **Timezone:** Display timestamps in IST (UTC+5:30). Backend uses `datetime.datetime.now(timezone.utc)` + frontend formats with Intl.DateTimeFormat.
- **Currency & payments:** If adding Razorpay/PhonePe payment links, ensure backend handles INR + GST separately.

### Audience considerations
- **ISP throttling:** Some Indian ISPs throttle HTTPS or deprioritize foreign CDNs. Cloudflare + Fly's India presence mitigate this.
- **Mobile-first:** 80%+ of Indian internet traffic is mobile. Ensure frontend is mobile-optimized; test with slow 3G (see Lighthouse settings).
- **Contributor onboarding:** Indian contributors may prefer local payment methods (UPI, Razorpay) — scope for future feature.

### Monitoring & support
- **Error tracking:** Integrate Sentry for real-time error alerts. ISP issues, VPN blocks, or throttling may cause silent failures.
- **Uptime monitoring:** Use Uptime Robot or Fly's built-in alerts to catch outages. India's internet can be flaky; alerts help catch regressions.

---

## 7. Known gaps / follow-ups

- [ ] `backend/.env` removal from git history (post-public-launch concern)
- [ ] Edge-cache `GET /api/articles/*` on Cloudflare to defer the Neon tipping point — implement when read traffic > 5k/day
- [ ] Sentry or BetterStack integration once errors become non-trivial
- [ ] Email sending (Resend free tier) when contributor approval emails become a feature
