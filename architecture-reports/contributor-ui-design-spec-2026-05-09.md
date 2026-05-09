# Contributor Onboarding & Moderation — UI Design Spec
**Date:** 2026-05-09
**Mode:** Frontend Design Spec
**Epic:** contributor-onboarding-moderation

---

## Shared decisions

- **Contributor layout:** `ContributorLayout` mirrors `AdminLayout` — header + sidebar (`ContributorNav`) + content. New file, not a copy.
- **ContributorNav:** single entry "My Articles" in v1. "← Back to Site" link at top (same as AdminNav).
- **Article body in review panel:** TipTap `RichEditor.tsx` in `editable={false}` mode.
- **Date format:** relative (`formatRelativeTime`) + absolute on hover (native `title` attr or `Tooltip`).
- **Signup form route:** `/become-a-contributor` — standalone public page with `SiteHeader` + `SiteFooter`.
- **Toast:** `sonner` library to be added (not yet installed). All surfaces use it for action feedback.
- **Shadcn components to add:** `Textarea`, `Toast/Sonner`. Existing: `AlertDialog`, `Button`, `AlertDialog`.

---

## Surface 1 — Super-admin Signup Queue (`/admin/applicants`) — US-003

### User story
Super-admin reviews pending contributor applications, expands each to see details, and approves or rejects inline.

### Layout
```
AdminLayout shell — AdminNav gains:
  [UserPlus icon]  Applicants   {N badge if pending > 0}
  [FileCheck icon] Submissions  {N badge if pending > 0}

Content area (p-8 max-w-5xl):
┌─────────────────────────────────────────────────┐
│ h1: Applicants   [badge: N pending]              │
├─────────────────────────────────────────────────┤
│ ┌── List (divide-y rounded-lg border bg-card) ─┐ │
│ │ Name | Email | Applied | [expand-toggle]      │ │
│ ├───────────────────────────────────────────────┤ │
│ │ Jane Doe | jane@... | 3 days ago  [ChevronDown│ │
│ │  ▼ expanded panel (bg-muted/40 border-t p-4): │ │
│ │    Bio: ...                                   │ │
│ │    Reason: ...                                │ │
│ │    Links: [ExternalLink] url1                 │ │
│ │    Sample: [ExternalLink] url                 │ │
│ │    [Reject]  [Approve]        (right-align)   │ │
│ ├───────────────────────────────────────────────┤ │
│ │ ...                                           │ │
│ └───────────────────────────────────────────────┘ │
│ Empty: "No pending applications" (centred, muted) │
└─────────────────────────────────────────────────┘
```

### Component map
- Page: `<main className="p-8 max-w-5xl">`
- List: `<ul>` with `divide-y rounded-lg border bg-card`
- Row: `<li>` with `flex items-center gap-4 px-4 py-3`
- Expand toggle: `<button aria-expanded aria-controls>` + `ChevronDown`/`ChevronUp` (lucide)
- Expanded panel: `<div id="{id}-panel">` with `bg-muted/40 border-t p-4 space-y-3`
- External links: `<a target="_blank" rel="noopener noreferrer">` + `ExternalLink` icon (16px, inline)
- Approve: `<Button variant="default" size="sm">Approve</Button>`
- Reject: `<Button variant="outline" size="sm" className="text-destructive border-destructive/30">Reject</Button>`
- Confirmation: `AlertDialog` (installed) — same pattern as `AdminArticlesPage`
- Approve confirmation: standard dialog → on confirm → second dialog shows temp password
- Temp password dialog: `AlertDialog` with mono-font PIN display + copy button
- Pending badge: `<span className="... bg-destructive text-destructive-foreground rounded-full">N</span>` — same as AdminNav
- Skeleton: `animate-pulse h-16 bg-muted rounded` × 3
- Empty: `<p className="text-muted-foreground text-center py-12">`
- Error: `<p role="alert" className="text-destructive">` + `<Button variant="outline">Retry</Button>`
- Toast: `sonner` for action success/failure feedback

### Temp password dialog (shown after approve confirmation)
```
AlertDialog:
  Title: "Account created"
  Body:
    p: "Share this temporary password with the contributor manually:"
    div.font-mono.bg-muted.rounded.px-4.py-3.text-xl.tracking-widest.text-center:
      {temp_password}   [Copy icon button]
    p.text-xs.text-muted-foreground.mt-2:
      [AlertTriangle icon] This won't be shown again.
  Footer: [Done] (closes dialog, removes row)
```
Copy button: `navigator.clipboard.writeText()` — icon swaps `Copy` → `Check` for 2s feedback.

### States
| State | UI |
|-------|-----|
| Loading | 3 skeleton rows |
| Loaded | Rows sorted newest-first |
| Row expanded | Panel renders inline below row |
| Approve in-flight | Both buttons disabled + spinner on Approve |
| Approve success | Temp password dialog shown; row removed after Done |
| Reject in-flight | Both buttons disabled + spinner on Reject |
| Reject success | Row removed; toast "Application rejected" |
| Action failure | Row restored; toast "Action failed — please try again" |
| Empty | "No pending applications" centred |
| Load error | Alert text + Retry button |

### Tokens & spacing
- Container: `p-8 max-w-5xl`
- Row: `px-4 py-3 flex items-center gap-4`
- Panel: `px-4 py-4 bg-muted/40 border-t space-y-3`
- Name: `text-sm font-medium text-card-foreground`
- Email/date: `text-xs text-muted-foreground`

### Accessibility
- `<ul role="list">`; `<li>` for each applicant
- Expand toggle: `aria-expanded`, `aria-controls="{id}-panel"`, `aria-label="Expand {name}'s application"`
- Panel: `aria-live="polite"` wrapping div
- Approve/Reject: `aria-label="Approve {name}" / "Reject {name}"`
- External links: `aria-label="Open {url} (opens in new tab)"`
- `AlertDialog` focus trap (built-in Shadcn)

---

## Surface 2 — Super-admin Submission Review Queue (`/admin/submissions`) — US-010

### User story
Super-admin reads submitted contributor articles and approves or requests revisions with plain-text notes.

### Layout
```
Content area (p-8 max-w-5xl):
┌─────────────────────────────────────────────────┐
│ h1: Submissions    [badge: N awaiting]           │
├─────────────────────────────────────────────────┤
│ ┌── List ──────────────────────────────────────┐ │
│ │ Contributor | Title | Submitted | [expand]    │ │
│ ├──────────────────────────────────────────────┤ │
│ │ Row expanded:                                 │ │
│ │  ┌── TipTap read-only (max-h-96 scroll) ────┐ │ │
│ │  │  <rendered article body>                 │ │ │
│ │  └──────────────────────────────────────────┘ │ │
│ │                                               │ │
│ │  [Request Revisions]  [Approve]  (right-align)│ │
│ │                                               │ │
│ │  — after "Request Revisions" click: —         │ │
│ │  Label: "Feedback notes"                      │ │
│ │  [Textarea min-h-120px]                       │ │
│ │  [NNN / 2000]                                 │ │
│ │  [Cancel]  [Send Feedback]       (right-align)│ │
│ └──────────────────────────────────────────────┘ │
│ Empty: "No articles awaiting review"             │
└─────────────────────────────────────────────────┘
```

### Component map
- Same list/row/expand/skeleton/empty/error pattern as Surface 1
- TipTap body: `RichEditor` with `editable={false}`, wrapped in `max-h-96 overflow-y-auto border rounded-md p-4 prose prose-sm dark:prose-invert`
- Request Revisions: `<Button variant="outline" size="sm">` — clicking it replaces action buttons with textarea section inline
- Approve: `<Button variant="default" size="sm">` — `AlertDialog` confirmation before API call
- Textarea: `<textarea className="w-full rounded-md border bg-background px-3 py-2 text-sm min-h-[120px] max-h-[240px] resize-y">`
- Char count: `<span className="text-xs text-muted-foreground">{count} / 2000</span>` — `text-destructive` when > 1900
- Send Feedback: `<Button variant="default" size="sm" disabled={!notes.trim() || notes.length > 2000}>`
- Cancel: `<Button variant="ghost" size="sm">` — restores the Approve + Request Revisions buttons

### States
| State | UI |
|-------|-----|
| Loading | 3 skeleton rows |
| Loaded | Rows sorted oldest-first (oldest submission first) |
| Row expanded | TipTap body + action buttons |
| Revisions mode | Textarea + Send/Cancel replace action buttons |
| Send in-flight | Textarea `readOnly`; Send button disabled + spinner |
| Approve in-flight | Buttons disabled + spinner |
| Success (either) | Row removed; toast message |
| Failure | Row restored; toast "Action failed — please try again" |
| Empty | "No articles awaiting review" |
| Load error | Alert + Retry |

### Tokens & spacing
- TipTap wrapper: `max-h-96 overflow-y-auto border rounded-md p-4 mt-3`
- Notes section: `mt-4 space-y-2`
- Char count row: `flex justify-end`

### Accessibility
- Same expand toggle pattern as Surface 1
- Textarea: `id="notes-{id}"`, `aria-label="Feedback notes"`, `aria-required="true"`
- Inline error on empty submit: `role="alert"` below textarea
- Send button: `aria-disabled="true"` when disabled (not just HTML `disabled`)

---

## Surface 3 — Contributor Dashboard (`/contributor/dashboard`) — US-007

### User story
Contributor sees their own drafts, tracks status, reads revision notes, and starts or edits drafts.

### Layout
```
ContributorLayout (new — mirrors AdminLayout):
  ContributorNav sidebar (w-56, border-r):
    [← Back to Site]
    — Contributor —
    [FileText] My Articles

Content (p-8 max-w-4xl):
┌─────────────────────────────────────────────────┐
│ h1: My Articles              [+ New Article]     │
├─────────────────────────────────────────────────┤
│ ┌── List ──────────────────────────────────────┐ │
│ │ Title         [Status badge]  Updated  Action │ │
│ ├──────────────────────────────────────────────┤ │
│ │ "How I..."  [Revisions ▼]   2d ago  [Edit]   │ │
│ │  ▼ feedback panel (amber left-border):        │ │
│ │    "Please expand section 2 and..."           │ │
│ │                                               │ │
│ │ "Intro to Y"  [Submitted]  5d ago    —        │ │
│ │   [Withdraw]  (muted text-link below title)   │ │
│ │                                               │ │
│ │ "Notes on Z"  [Published]  12d ago  [View →] │ │
│ └──────────────────────────────────────────────┘ │
│                                                   │
│ Empty: "You haven't written anything yet"         │
│        [Write your first article] (Button)        │
└─────────────────────────────────────────────────┘
```

### Status badge styles (text label always present)
| Status | Classes |
|--------|---------|
| `draft` | `bg-muted text-muted-foreground` |
| `submitted` | `bg-blue-500/10 text-blue-600 dark:text-blue-400` |
| `revisions_requested` | `bg-amber-500/10 text-amber-600 dark:text-amber-400` |
| `published` | `bg-green-500/10 text-green-600 dark:text-green-400` |

All badges: `inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium`

### Revision notes panel
Only on `revisions_requested`:
```
div.mt-2.border-l-2.border-amber-500.pl-4.py-2.bg-amber-500/5:
  p.text-sm.text-foreground.whitespace-pre-wrap: {revision_notes}
```
Toggle: "View feedback" / "Hide feedback" — `<button aria-expanded>` with `ChevronDown`/`ChevronUp`

### Actions per status
| Status | Action |
|--------|--------|
| `draft` | `<Button variant="outline" size="sm">Edit</Button>` → navigate to editor |
| `submitted` | `—` (no primary action); "Withdraw" as `<button className="text-xs text-muted-foreground underline">` below title |
| `revisions_requested` | `<Button variant="outline" size="sm">Edit</Button>` → navigate to editor |
| `published` | `<Button variant="ghost" size="sm">View →</Button>` → public article URL |

Withdraw: `AlertDialog` confirmation — "Withdraw this submission? It will return to draft."

### Component map
- `ContributorLayout`: new file at `src/routes/contributor/ContributorLayout.tsx`
- `ContributorNav`: new file at `src/components/layout/ContributorNav.tsx`
- List: same `<ul> divide-y rounded-lg border bg-card` pattern
- Status badge: inline `<span>` (Tailwind only)
- Feedback panel: `<div>` with amber left-border
- Empty state: `<div className="text-center py-16 space-y-4">`
- Withdraw: `AlertDialog`
- Toast: `sonner`

### Accessibility
- Status badges: text label is the content; no colour-only state
- "View feedback" toggle: `aria-expanded`, `aria-controls`
- Feedback panel: `aria-live="polite"`
- Withdraw button: `aria-label="Withdraw {title}"`

---

## Surface 4 — Contributor Draft Editor (`/contributor/editor/new`, `/contributor/editor/:id`) — US-008

### User story
Contributor writes, autosaves, and submits a draft using the TipTap rich-text editor.

### Layout
```
ContributorLayout shell

Content (max-w-3xl mx-auto px-4 pt-8 pb-24):

[Revision notes banner — amber, only if revisions_requested]
┌──────────────────────────────────────────────────────┐
│ ✏ Feedback from editor: "Please expand..."  [∨ more] │
└──────────────────────────────────────────────────────┘

[Title input]
<input type="text"
  placeholder="Article title"
  className="w-full text-2xl font-bold border-none
             bg-transparent focus:outline-none
             placeholder:text-muted-foreground mb-6" />

[RichEditor.tsx — editable]
toolbar + body area, grows with content

[Sticky footer bar — border-t bg-background]
┌──────────────────────────────────────────────────────┐
│ [save-status indicator]   [Save now]  [Submit for →] │
└──────────────────────────────────────────────────────┘
```

### Save state indicator
```
"Saved"           — Check icon (text-green-500) + text-xs text-muted-foreground
"Saving…"         — Loader2 animate-spin + text-xs text-muted-foreground
"Not saved"       — AlertCircle icon (text-destructive) + text-xs text-destructive
```
"Save now" button: `<Button variant="outline" size="sm">` — visible only in "Not saved" state

### Submit button states
| State | Rendering |
|-------|-----------|
| Default | `<Button variant="default">Submit for review</Button>` |
| Cap reached | `<Button disabled aria-disabled="true">Submit for review</Button>` + `title` tooltip |
| In-flight | `<Button disabled><Loader2 /> Submitting…</Button>` |
| Read-only (submitted) | Hidden; replaced by muted banner |
| Read-only (published) | Hidden; "View published article →" link shown |

### Revision notes banner (revisions_requested only)
```
div.bg-amber-500/10.border.border-amber-500/30.rounded-md.px-4.py-3.mb-6:
  div.flex.items-start.gap-2:
    Pencil icon (amber, h-4 w-4 mt-0.5)
    div:
      p.text-sm.font-medium: "Feedback from editor"
      p.text-sm.text-muted-foreground.line-clamp-3: {revision_notes}
      [Show more] toggle if truncated
```

### Read-only banner (submitted / published)
```
div.bg-muted.rounded-md.px-4.py-3.text-sm.text-muted-foreground.text-center:
  "This article is [under review / published] — editing is disabled."
```

### Unsaved changes guard
React Router `useBlocker` — triggers `AlertDialog`:
- Title: "Unsaved changes"
- Description: "You have unsaved changes. Leave anyway?"
- Actions: [Stay] (cancel) | [Leave] (confirm + navigate)

### Sticky footer
```
div.fixed.bottom-0.left-56.right-0.border-t.bg-background.px-8.py-3:
  (left-56 accounts for ContributorNav sidebar width)
  div.flex.items-center.justify-between:
    [save status indicator]
    div.flex.gap-2:
      [Save now — conditional]
      [Submit for review]
```

### Tokens & spacing
- Content: `max-w-3xl mx-auto px-4 pt-8 pb-24` (`pb-24` clears the sticky footer)
- Title input: `text-2xl font-bold mb-6`
- Footer: `fixed bottom-0 left-56 right-0 border-t bg-background px-8 py-3`

### Accessibility
- Title: `aria-label="Article title"`, `id="article-title"`
- TipTap region: `role="textbox"`, `aria-label="Article body"`, `aria-multiline="true"`
- Revision banner: `aria-live="polite"` (appears when status loads)
- Submit disabled: `aria-disabled="true"` + `aria-describedby` linking to tooltip
- Unsaved changes dialog: `AlertDialog` focus trap

---

## Surface 5 — Contributor Signup Form (`/become-a-contributor`) — US-001

### User story
Unauthenticated visitor applies to become a contributor on the publication.

### Layout
```
Standalone page — SiteHeader + SiteFooter (existing), no sidebar

max-w-2xl mx-auto px-4 py-16:

h1: "Write for us"                    text-3xl font-bold
p:  "We publish thoughtful..."        text-muted-foreground mt-2 mb-8

┌── Form card (border rounded-xl p-8 bg-card space-y-6) ───────┐
│  [Error/rate-limit banner — top, conditional]                  │
│                                                                │
│  Name *           [input]                                      │
│  Email *          [input type=email]                           │
│                                                                │
│  <Separator + "About you" label>                               │
│                                                                │
│  Bio *            [textarea 3 rows]                            │
│  50–500 chars     NNN / 500 (right-aligned, muted)             │
│                                                                │
│  Reason *         [textarea 4 rows]                            │
│  50–1000 chars    NNN / 1000                                   │
│                                                                │
│  <Separator + "Optional" label>                                │
│                                                                │
│  Links (optional) [input] [+ Add another link] (up to 3)      │
│  Sample URL       [input]                                      │
│  (optional)                                                    │
│                                                                │
│                   [Apply to contribute →]  (w-full Button)     │
└────────────────────────────────────────────────────────────────┘

Success state (replaces card):
┌────────────────────────────────────────────────────────────────┐
│  [CheckCircle2 icon — green h-12 w-12 mx-auto]                 │
│  h2: "Application received"                                    │
│  p:  "We'll review your application and be in touch."          │
└────────────────────────────────────────────────────────────────┘
```

### Error banner (top of form — 429, 409, network)
```
div.bg-destructive/10.border.border-destructive/30.rounded-md.px-4.py-3:
  role="alert"
  p.text-sm.text-destructive: {error message}
```
409 cooldown variant: includes `eligible_from` date formatted as "You may reapply after [date]."

### Field-level errors
```
p.text-destructive.text-xs.mt-1[role="alert"][id="field-error-{name}"]
```
Each field: `aria-describedby="field-error-{name}"` when error is present.

### Links section (optional)
- Starts with 1 input
- "+ Add another link" button appends up to 3 (disappears at max)
- Each link input has a remove button (×) when more than 1 exists

### Component map
- Page: no layout shell; direct `SiteHeader` + `SiteFooter` import
- Card: `<div className="border rounded-xl p-8 bg-card space-y-6">`
- Separator sections: `<Separator>` (installed) + `<p className="text-xs text-muted-foreground uppercase tracking-wider">`
- Textareas: native styled textarea (add Shadcn Textarea component)
- Char count: `<span className="text-xs text-muted-foreground text-right block">NNN / MAX</span>`
- Submit: `<Button className="w-full">` with `Loader2` spinner when in-flight
- Success: conditional render replacing the card

### Tokens & spacing
- Page: `max-w-2xl mx-auto px-4 py-16`
- Card: `border rounded-xl p-8 bg-card space-y-6`
- Success: `border border-green-500/30 bg-green-500/10 rounded-xl p-12 text-center`

### Accessibility
- `<form aria-label="Contributor application">`
- All fields: `<label htmlFor>` + `<input id>` pairs
- Textareas: same
- Error messages: `role="alert"` + `aria-describedby` on field
- Success: `aria-live="polite"` region
- Submit in-flight: `aria-busy="true"` on form

---

## Surface 6 — First-login Password Change (`/contributor/change-password`) — US-006a

### User story
Newly approved contributor sets their own password on first login.

### Layout
```
Standalone page (no sidebar — full-page centred like LoginPage):

max-w-md mx-auto px-4 py-20:

h1: "Welcome, {name}"              text-2xl font-bold
p:  "Set a password to get started."  text-muted-foreground mt-1 mb-8

┌── Card (border rounded-xl p-8 bg-card space-y-6) ────────────┐
│  New password *     [____________] [Eye toggle]                │
│  Confirm password * [____________] [Eye toggle]                │
│                                                                │
│  Password requirements (ul, text-xs, space-y-1):              │
│  ○/✓ 8 or more characters                                      │
│  ○/✓ 1 uppercase letter                                        │
│  ○/✓ 1 number                                                  │
│  ○/✓ 1 special character                                       │
│                                                                │
│                     [Set password →]  (w-full Button)          │
└────────────────────────────────────────────────────────────────┘

Expired temp password state (shown instead of form):
┌────────────────────────────────────────────────────────────────┐
│  [AlertTriangle icon — amber, h-12 w-12 mx-auto]               │
│  h2: "Temporary password expired"                              │
│  p:  "Please contact the administrator to receive a new one."  │
└────────────────────────────────────────────────────────────────┘
```

### Password rules list (live validation)
```
<ul className="space-y-1" aria-live="polite">
  {rules.map(rule => (
    <li className={rule.met ? "text-green-600 dark:text-green-400" : "text-muted-foreground"}>
      {rule.met ? <CheckCircle2 h-3 w-3 /> : <Circle h-3 w-3 />}
      {rule.label}
    </li>
  ))}
</ul>
```

### States
| State | UI |
|-------|-----|
| Default | Form ready; rules all muted/unmet |
| Typing | Rules update live — green check per rule met |
| Mismatch | Inline error on confirm field; focus moves to it |
| Weak password | Inline error on new_password; specific rule named |
| In-flight | Button disabled + Loader2 spinner |
| Success | Redirect to `/contributor/dashboard` (no success screen) |
| Expired | Expired state shown instead of form |

### Component map
- Password fields: `<input type="password">` with show/hide toggle
- Eye toggle: `<button type="button" aria-label="Show/Hide password" aria-pressed>` + `Eye`/`EyeOff`
- Rules list: `<ul aria-live="polite">` with per-rule `<li>`
- Rule icon: `Circle` (unmet) → `CheckCircle2` (met), both lucide
- Submit: `<Button className="w-full">`
- Expired: conditional render replacing the card

### Tokens & spacing
- Page: `max-w-md mx-auto px-4 py-20`
- Card: `border rounded-xl p-8 bg-card space-y-6`
- Rules: `text-xs space-y-1 flex items-center gap-1.5`

### Accessibility
- Password fields: `aria-describedby` linking to error + rules list
- Eye toggle: `aria-label`, `aria-pressed`
- Rules list: `aria-live="polite"` — screen reader announces rule changes
- Error messages: `role="alert"`

---

## Shadcn components to install before implementation

| Component | Used in |
|-----------|---------|
| `sonner` (toast) | All surfaces — action feedback |
| `Textarea` | Surface 2 (revision notes), Surface 5 (bio, reason) |
| `Tooltip` | Surface 4 (submit cap tooltip) |

Install: `npx shadcn@latest add textarea tooltip` + `npm install sonner`

---

## New files to create

| File | Purpose |
|------|---------|
| `src/routes/contributor/ContributorLayout.tsx` | Contributor shell |
| `src/components/layout/ContributorNav.tsx` | Contributor sidebar nav |
| `src/routes/contributor/ContributorDashboardPage.tsx` | US-007 |
| `src/routes/contributor/ContributorEditorPage.tsx` | US-008 |
| `src/routes/contributor/ContributorChangePasswordPage.tsx` | US-006a |
| `src/routes/admin/AdminApplicantsPage.tsx` | US-003 |
| `src/routes/admin/AdminSubmissionsPage.tsx` | US-010 |
| `src/routes/BecomeContributorPage.tsx` | US-001 |

## AdminNav additions
```tsx
<NavLink to="/admin/applicants" className={linkClass}>
  <UserPlus className="h-4 w-4" aria-hidden="true" />
  Applicants
  {applicantCount > 0 && <PendingBadge count={applicantCount} />}
</NavLink>
<NavLink to="/admin/submissions" className={linkClass}>
  <FileCheck className="h-4 w-4" aria-hidden="true" />
  Submissions
  {submissionCount > 0 && <PendingBadge count={submissionCount} />}
</NavLink>
```
