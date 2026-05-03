# US-008 — Admin: Rich Editor and Publish Workflow

**Epic:** technology-blog-portal
**Priority:** P0
**Persona:** Author (Sayan)

## Story Statement

**As the** author
**I want** to write or edit a blog post in a rich editor and publish it with metadata (quarter, summary, tags, related articles)
**So that** readers can discover and read my content

## Context

The editor is used for both new articles (blank) and pre-populated drafts from document upload (US-007). The summary field (plain text, max 300 characters) is required at publish time — it feeds the search index (US-003). Quarter assignment is automatic from the article's UTC publish date; the author can optionally set a theme title per quarter which is shared across all articles published in that quarter. Auto-save runs every 30 seconds. Related articles are selected from existing published articles, maximum 3.

## Acceptance Criteria

### Scenario 1 — Happy: article published
**Given** the author has a draft open with all required fields present (title, summary, body) and clicks "Publish"
**When** the publish action executes
**Then** the article is published immediately with its publish timestamp set to the current UTC time; the article appears on the home page and in the quarterly archive; the author is redirected to the published article URL

### Scenario 2 — Happy: draft saved
**Given** the author clicks "Save Draft"
**When** the action completes
**Then** the draft is saved within 1 s and a "Saved" confirmation indicator appears; the article is not publicly visible

### Scenario 3 — Error: publish with missing required fields
**Given** the author clicks "Publish" with the title or summary field empty
**When** the form validates
**Then** inline errors identify the missing fields and publish does not proceed

### Scenario 4 — Happy: article unpublished
**Given** the author sets a live published article to "Draft" status from the admin
**When** the action completes
**Then** the article is removed from all public views (home page, archive, search results, and direct URL which returns 404) within 5 s

### Scenario 5 — Edge: auto-save
**Given** the author is actively editing and has not manually clicked Save Draft
**When** 30 seconds elapse since the last save
**Then** the draft is saved automatically; an "Auto-saved" indicator appears briefly; editor interaction is not blocked during the save

## Behavioral Contract

**Inputs:**
- Title: required, 1–200 characters
- Summary: required, 1–300 characters, plain text
- Body: required, rich text supporting h2/h3 headings, bold, italic, inline code, code blocks, blockquote, bullet lists, numbered lists, links, and images
- Tags: optional, max 5 tags, each tag 50 characters maximum
- Related article IDs: optional, max 3, selected from existing published articles
- Quarter theme title: optional, per quarter, shared across all articles published in that quarter
- Action: publish, save draft, or unpublish

**Outputs:**
- Article record with status (published or draft)
- Quarter record updated if a theme title was set

**Side effects:**
- Published article immediately visible in home page, archive, and search index
- Unpublished article removed from all public views within 5 s
- Auto-save runs every 30 s without user action

## Non-Functional Requirements

| Attribute | Requirement |
|-----------|-------------|
| Performance | Draft save completes within 1 s; publish completes within 3 s; auto-save does not block editor interaction |
| Accessibility | WCAG 2.2 AA: rich text editor supports keyboard-only operation; all toolbar buttons have accessible labels |
| Auth | Editor accessible only to authenticated admin session |
| Data integrity | Auto-save must not overwrite a more recent server-side save; last-write timestamp checked before writing |

## Out of Scope

- Collaborative editing
- Version history / revision history
- Scheduled future publish
- Cover image upload (planned future)

## Dependencies

- US-007: pre-populated drafts from document upload arrive in this editor
- US-001: published articles appear on the home page
- US-003: summary field is required for search indexing
- US-004: article publish date determines quarterly assignment

## Open Questions

**For architect:** Which rich text editor library — TipTap, ProseMirror, or Quill? Must support code blocks with syntax highlighting and be fully keyboard accessible.

**For designer:** Editor layout — full-screen distraction-free mode vs split editor/preview vs sidebar metadata panel?
