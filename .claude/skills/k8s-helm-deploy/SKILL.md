---
name: k8s-helm-deploy
description: How this repo builds, ships and verifies releases on Kubernetes - GHCR images, the Helm chart in deploy/helm/app, per-environment values, the CD pipeline (dev → staging → prod with GitHub Environment approvals), preview environments, smoke checks and rollback. Use for any CI/CD, Docker, Helm or deployment task.
---
# Build and deploy (GHCR + Helm + GitHub Actions)

## Artifacts
- Images: `ghcr.io/<owner>/<repo>/api:<tag>` and `.../web:<tag>`; tag = git SHA (immutable) + semver on releases.
  Build once, promote the same digest through environments — never rebuild per environment.
- Chart: `deploy/helm/app` with `values.yaml` (defaults) + `values-dev.yaml`, `values-staging.yaml`, `values-prod.yaml`.
  Namespaces: `app-dev`, `app-staging`, `app-prod`, previews `pr-<number>`.

## Pipeline (`.github/workflows/cd.yml`)
| Trigger | Job | Environment gate |
|---|---|---|
| push to `main` | build + push images (SHA) → deploy **dev** | `dev` env: required reviewer |
| release published `vX.Y.Z` | retag images → deploy **staging** → smoke | `staging` env: required reviewer |
| after staging success | deploy **prod** → smoke | `prod` env: required reviewers + wait timer |
| PR labelled `preview` | deploy `pr-<n>` (prototypes enabled) | none (ephemeral, deleted on PR close) |

Every deploy goes through the **deployment harness** (below): `plan → preflight → helm upgrade --wait → verify`, and on
failure `diagnose → rollback`. We deliberately do not use `--atomic`: it deletes the failed pods before anyone can read why.
Migrations run in the chart's pre-upgrade Job (see db-migrations skill).

## Chart conventions
- Routing: ingress `/api/*` → api service, everything else → web. Probes: api `/api/healthz` + `/api/readyz`, web `/healthz`.
- `resources.requests/limits` on every container; `securityContext`: non-root, read-only root FS, drop ALL caps.
- Config: non-secret env in values; secrets come from an existing K8s Secret (`existingSecret`) managed outside the
  chart (External Secrets / Sealed Secrets). Never put secret values in values files.
- HPA for api/web in staging/prod; PodDisruptionBudget `minAvailable: 1`.

## Deployment harness (`scripts/harness/harness.py`, config `deploy/harness/harness.json`)
One config file drives namespaces, values files, required secret key names and smoke paths. Add an environment or a secret
key there, not in workflows.
| Step | What it does automatically |
|---|---|
| `plan` | env → namespace, values file, chart args (incl. ExternalSecret keys) |
| `preflight` | tag/host sanity, no literal secrets in values files, `helm template`, cluster reachable, required Secret **keys** exist |
| `verify` | rollout, pods Ready, 0 restarts, image tag == target, smoke URLs, ExternalSecret synced → GO / NO-GO |
| `diagnose` | pods, warning events, previous-container + migration logs, helm history → likely causes (redacted) |
| `rollback` | CI only: if the newest revision is `failed`, roll back to the previous one |

Secrets: values never appear in Git, logs or reports. Either create `app-secrets` out of band, or enable
`secrets.externalSecrets` in the config and the chart renders an ExternalSecret from `requiredKeys`.
Agents use the read-only targets: `make deploy-preflight|deploy-verify|deploy-diagnose env=… tag=… host=…`.
Tests: `make test-harness`. Runbook: `docs/runbooks/deploy-harness.md`.

## Verify a deployment (read-only)
Prefer `make deploy-verify env=<env> tag=<version> host=<host>`; manual equivalent:
`kubectl -n app-<env> rollout status deploy/app-api` · pods Ready, 0 restarts · `curl -fsS https://<host>/api/readyz` ·
running image tag equals the release · no new errors in logs for 10 minutes · key dashboards normal.

## Rollback
1. Fastest: `helm -n app-<env> rollback app <previous-revision>` (human-approved; check `helm history app`).
2. Or re-run `cd.yml` for the previous release tag.
3. Migrations are forward-only in prod: roll back code, keep schema (expand/contract makes this safe).
