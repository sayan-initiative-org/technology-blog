---
description: Phase 7 – Deployment verification. Devops-engineer checks a dev/staging/prod rollout read-only and returns GO / NO-GO with evidence
argument-hint: "<dev|staging|prod> <version or sha>"
---
# /deploy-verify — is it healthy?

Arguments: $ARGUMENTS (environment, version)

1. Delegate to **devops-engineer**: "Verify the deployment of $ARGUMENTS following the k8s-helm-deploy skill (CD run,
   rollout status, pods, image tag, readiness endpoint, smoke URLs, last 10 min of error logs). Return GO / NO-GO
   with evidence."
2. For staging: also have **test-engineer** run the Playwright smoke suite against staging
   (`BASE_URL=https://<staging-host> pnpm --dir apps/web e2e --grep @smoke`).
3. Post the result as a comment on the GitHub release (`gh release view <version>` → comment on the release PR) and on
   each included issue.

## 🛑 Human gate
- **GO on staging** → "Approve the `prod` deployment in GitHub Actions, then run `/deploy-verify prod <version>`."
- **GO on prod** → "Run `/deliver <issue>` for each included issue."
- **NO-GO** → show the evidence and the exact rollback command from the release notes. Do NOT run it; the hook will ask
  you to approve `helm rollback` if you want me to execute it.
