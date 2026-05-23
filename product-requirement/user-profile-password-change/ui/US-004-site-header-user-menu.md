---
id: US-004
epic: EPIC-user-profile-password-change
title: SiteHeader user menu entry point
domain: UI
status: draft
priority: P1
estimate: S
created: 2026-05-23
updated: 2026-05-23
depends_on: [US-003]
tags: [navigation, header, auth, accessibility]
---

# SiteHeader User Menu Entry Point

## Story
**As a** admin or super_admin user
**I want** a user menu in the site header that links to my profile settings
**So that** I can find the profile page without hunting through the UI

## Context
**Epic:** [User Profile & Password Change](../EPIC.md)
**Journey point:** Entry point — the persona has just landed on any page in the app and needs to navigate to their profile settings to change their password or update their details.
**Why now:** US-003 delivers the `/profile` page, but without a discoverable nav entry point the page is unreachable in normal use. US-004 completes the navigation loop and makes the epic's value accessible.

## Acceptance criteria (Given-When-Then)

### Scenario 1: Authenticated user sees menu trigger
- **Given** the user is authenticated (any role) and `SiteHeader` is rendered
- **When** the page loads
- **Then** a user menu trigger is visible in the header displaying the user's name (truncated to 20 chars) or avatar initials
- **And** login/signup links are hidden from the DOM
- **And** the trigger carries `aria-haspopup="menu"` and `aria-expanded="false"`

### Scenario 2: Navigate to profile
- **Given** the user menu trigger is visible
- **When** the user clicks the trigger and the dropdown opens
- **And** the user clicks "Profile"
- **Then** the dropdown closes
- **And** the browser navigates to `/profile` via React Router (no full reload)
- **And** focus moves to the `ProfilePage` heading

### Scenario 3: Log out
- **Given** the user menu dropdown is open
- **When** the user clicks "Log out"
- **Then** `clearSession()` is called
- **And** `TOKEN_KEY`, `USER_KEY`, and `MCP_KEY` are cleared from `localStorage`
- **And** the user is redirected to `/`
- **And** the user menu trigger is replaced by the "Log in" link (and any unauthenticated links determined by the designer)

### Scenario 4: Unauthenticated state
- **Given** no valid JWT is present in `localStorage`
- **When** `SiteHeader` renders
- **Then** the user menu trigger is not present in the DOM
- **And** a "Log in" link is visible and navigates to `/login`
- **And** no `aria-haspopup` or ARIA menu role is present in the header

### Scenario 5: Keyboard navigation
- **Given** the user menu trigger has keyboard focus
- **When** the user presses Enter or Space
- **Then** the dropdown opens and focus moves to the first menu item ("Profile")
- **When** the user presses ArrowDown
- **Then** focus moves to the next menu item ("Log out")
- **When** the user presses Escape
- **Then** the dropdown closes and focus returns to the trigger
- **When** the user presses Tab while the dropdown is open
- **Then** the dropdown closes without trapping focus, and focus continues to the next focusable element in natural tab order

## Behavioral contract
**Component modified:** `SiteHeader` (existing)
**File:** `frontend/src/components/layout/SiteHeader.tsx`

**Inputs:**
- `useAuth()` hook exposes `{ user, token, clearSession }` — no props added to `SiteHeader`
- `user.name` string — truncated at 20 characters with trailing ellipsis if longer

**Outputs / observable changes:**
- When `token` and `user` are truthy: Shadcn `DropdownMenu` trigger rendered in header; login/signup links removed from DOM
- Dropdown menu items: "Profile" (React Router `Link` to `/profile`) and "Log out" (calls `clearSession()` then `navigate("/")`)
- When `token` or `user` is falsy: trigger absent from DOM; "Log in" link rendered navigating to `/login`; presence of a "Sign up" link is a designer decision (see open questions)

**Side effects:**
- "Log out" path: `clearSession()` clears `localStorage` keys (`TOKEN_KEY`, `USER_KEY`, `MCP_KEY`) — this is existing `useAuth` behaviour, no new side effects introduced
- Navigation via React Router `useNavigate` — no full page reload
- No network requests — user data is already resident in `AuthContext` from login; `SiteHeader` does not trigger a re-fetch

## Non-functional requirements
- **Performance:** No additional network request on header render. User data is already in `AuthContext`; trigger renders synchronously with the page.
- **Accessibility:** WCAG 2.2 AA — trigger has `aria-haspopup="menu"`; `aria-expanded` reflects open/closed state dynamically; menu items carry `role="menuitem"`; Escape closes the dropdown and returns focus to the trigger. Implementation must follow the WAI-ARIA Menu Button pattern.
- **Keyboard:** Enter/Space opens the menu; ArrowDown/ArrowUp navigate between items; Tab closes the menu without trapping focus; no focus trap is permitted.
- **Responsive:** Trigger visible and usable at all breakpoints from 320px to 1440px. Dropdown must render within the viewport on mobile — no off-screen overflow on the trailing edge.
- **Name truncation:** `user.name` truncated at 20 characters with CSS or JS ellipsis — prevents header layout break on unusually long display names.
- **Shadcn constraint:** Must use `DropdownMenu` from `@/components/ui/dropdown-menu`. Do not implement a custom ARIA menu from scratch.
- **Rate-limit behavior:** Not applicable — this component makes no LLM or external API calls.
- **Error handling:** If `useAuth()` returns an unexpected shape (e.g. `user` present but `user.name` undefined), render the trigger with a safe fallback label (e.g. "Account") rather than crashing or displaying `undefined`.
- **Offline / degraded:** `SiteHeader` renders from in-memory `AuthContext`; no backend dependency at render time. Behaviour is identical online and offline for this component.
- **Security / privacy:** `clearSession()` must clear all three `localStorage` keys on log out. No PII is rendered beyond `user.name`, which is already present in the authenticated session.

## Out of scope for this story
- Role-specific menu items (e.g. "Admin panel" shortcut for admin/super_admin, "Contributor dashboard")
- Notification badge or unread count in the header
- Avatar image upload or display of a user-uploaded photo
- Mobile hamburger menu restructure — this story modifies the existing header only; no hamburger/drawer work
- Any changes to the `useAuth` hook itself beyond consuming its existing API

## Dependencies
- **Stories:** US-003 must ship first — the `/profile` route must exist before the menu link is wired
- **Backend prereqs:** _None._ — this is a pure frontend change consuming an existing auth hook
- **Frontend prereqs:**
  - `SiteHeader` — existing component at `frontend/src/components/layout/SiteHeader.tsx`
  - `useAuth` hook — `user`, `token`, and `clearSession` already exposed at `frontend/src/hooks/useAuth.tsx`
  - Shadcn `DropdownMenu` — already installed in the project at `@/components/ui/dropdown-menu`
  - React Router `Link` and `useNavigate` — already in project
- **Data / config:** _None._ — no new env vars, feature flags, or seed data required

## Open questions for architect
_None._

## Open questions for designer
1. **Unauthenticated header** — should the unauthenticated state show "Log in" only, or both "Log in" and "Sign up"? The behavioral contract assumes "Log in" only pending this decision.
2. **Trigger display** — should the trigger show the user's name as text, avatar initials (e.g. "SB" from "Sayan Banerjee"), or an icon combined with the name? The name-text approach is used as the working assumption.
3. **Role-specific shortcuts** — should admin or super_admin users see an "Admin panel" shortcut in the dropdown? Currently out of scope but designer should confirm if it belongs in a later iteration.

## Definition of Done
- [ ] All five acceptance scenarios pass (automated where practical)
- [ ] NFRs verified: no layout break at 320px; dropdown stays within viewport on mobile; name truncation confirmed at 21+ character names
- [ ] WCAG 2.2 AA verified: `aria-haspopup`, `aria-expanded`, `role="menuitem"` present; Escape returns focus to trigger; keyboard navigation follows WAI-ARIA Menu Button pattern
- [ ] "Log out" path clears all three `localStorage` keys in automated test
- [ ] Unauthenticated render confirms trigger is absent from DOM (not just hidden)
- [ ] Frontend tests: all scenarios covered; `/pr-review-frontend` passes
- [ ] No new network request introduced on header render (verified in browser DevTools Network tab)
- [ ] Designer open questions answered before implementation begins (trigger display and unauthenticated link set)
- [ ] Persona can navigate from any page → header trigger → /profile end-to-end in a fresh browser session
