---
name: security-checklist
description: Security review checklist for this Next.js + FastAPI + Kubernetes stack (OWASP Top 10 and API Top 10, secrets, dependencies, containers, Helm, GitHub Actions). Use when reviewing a diff or release for security, or when designing auth, data access or file handling.
---
# Security checklist

## API (FastAPI)
- [ ] Every new route requires auth unless explicitly public (and the PRD says so)
- [ ] Object-level authorization: queries filter by owner/org; other users get 404
- [ ] Function-level authorization: role/permission checked in the service
- [ ] Input validated by Pydantic with bounds (max lengths, enums, ranges); no `extra="allow"` on inputs
- [ ] No raw SQL string building; `text()` only with bound params
- [ ] No `subprocess`/`eval`/`pickle` on user data; file uploads: size/type limits, stored outside web root
- [ ] Outbound HTTP to user-supplied URLs is allow-listed (SSRF)
- [ ] Rate limits on auth, invites, password reset and other abusable endpoints
- [ ] Errors don't leak stack traces, SQL or internal IDs; logs don't contain secrets/PII

## Web (Next.js)
- [ ] No `dangerouslySetInnerHTML` with user data; URLs validated (`javascript:` blocked)
- [ ] Server Actions check auth themselves; no secrets in `NEXT_PUBLIC_*` or client bundles
- [ ] Cookies `HttpOnly; Secure; SameSite=Lax`; CSRF protection on mutations; CSP header configured

## Supply chain
- [ ] `pnpm audit --prod --audit-level high` and `pip-audit` clean; new deps justified in the PR
- [ ] Lockfiles committed; Dependabot enabled; GitHub Actions pinned to versions/SHAs

## Containers and Kubernetes
- [ ] Non-root user, minimal base image, no secrets in image layers; Trivy scan has no HIGH/CRITICAL fixable vulns
- [ ] securityContext: runAsNonRoot, readOnlyRootFilesystem, allowPrivilegeEscalation=false, drop ALL
- [ ] Resource limits set; NetworkPolicy restricts db access to api pods; secrets via existingSecret only

## CI/CD
- [ ] Workflows declare minimal `permissions:`; OIDC instead of long-lived cloud keys
- [ ] No `pull_request_target` that checks out untrusted PR code; secrets not exposed to forks
- [ ] Prod deploys require GitHub Environment reviewers

Severity: CRITICAL (exploitable now, data exposure) · HIGH (exploitable with conditions) · MEDIUM · LOW.
