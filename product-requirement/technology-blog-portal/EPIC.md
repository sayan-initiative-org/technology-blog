# EPIC: Personal Technology Blog Portal

**Epic slug:** technology-blog-portal
**Priority:** P0 (reading experience + admin upload-to-publish), P1 (home page discovery, archive, reactions, comments)
**Status:** Draft

## Persona

**Priya — The Practitioner**
Mid-level software engineer or tech lead. Arrives via Google, LinkedIn, or a shared link. Skims headlines fast, uses search, reads one article and may not return immediately. Measures value by: did I learn something actionable?

**Arjun — The Follower**
Tech professional who has read Sayan before and found value. Returns deliberately. Wants to know what is new, what Sayan recommends, and what the running themes are. Measures value by: did I stay current with Sayan's thinking?

**Author: Sayan**
The blog owner. Writes in Word/Notion/PDF externally, uploads to admin, reviews and publishes. Manages comments and curates recommendations.

## User Journey

**Priya:** Googling/LinkedIn → lands on article or home page → searches/browses → reads → may react or comment → leaves

**Arjun:** Decides to check Sayan's writing → home page → sees Latest + Recommended → reads newest or picks from quarterly chapter → reacts, comments → returns next time

**Sayan:** Writes in Word/Notion/PDF → opens admin → uploads document → reviews and edits transformed post → publishes → manages comments

## Problem

A personal tech blog is either a static site with no engagement surface, or a Medium/Substack post with no ownership. There is no good option for a technically-authored personal blog that feels like a growing, interconnected body of work, allows genuine reader interaction, and lets the author write anywhere and publish with minimal friction.

## Outcome and Success Signals

**Outcome:** Readers — both new and returning — can discover, read, and engage with Sayan's writing as a coherent, growing knowledge base. Sayan can publish from uploaded documents with minimal friction.

**Success signals:**
- A cold-arrival reader finds a relevant article via search within 30 seconds
- A returning reader sees what is new and what is recommended within 5 seconds of arriving
- Sayan can go from uploaded document to published post in under 10 minutes
- Readers leave reactions and comments on published articles
- Quarterly groupings with optional themes are navigable and feel curated

## USP Framing

This is not a feed — it is a living knowledge base with an author's voice. Quarterly groupings can be themed chapters. Articles connect to related articles. Search indexes title and author-written summary. The admin portal is upload-first, meeting the author where they already work — with a future AI layer designed in from the start.

## Scope

### In scope (v1)
- Public reader portal: home page, article reading, search, quarterly archive, reactions, comments
- Admin portal: document upload (PDF/DOCX), document-to-post transformation, rich editor for review/edit, publish workflow
- Basic comment moderation (approve/hide/delete/reply)
- Article metadata: tags, quarterly assignment, optional quarter theme title, related articles (manual linking, max 3)

### Out of scope (explicit)
- Email subscription / newsletter
- Agentic AI chat on articles (planned future — architect must account for extensibility in document ingestion pipeline)
- Reader accounts / authentication
- Monetization / paywalls
- Multi-author support
- Social sharing integrations beyond simple share buttons

## User Stories

| ID | Title | Persona | Priority |
|----|-------|---------|----------|
| US-001 | Home Page Discovery | Both | P1 |
| US-002 | Article Reading Experience | Both | P0 |
| US-003 | Search by Title and Summary | Practitioner | P0 |
| US-004 | Quarterly Archive Navigation | Follower | P1 |
| US-005 | Article Reactions | Both | P1 |
| US-006 | Comment Submission and Display | Both | P1 |
| US-007 | Admin: Document Upload and Transformation | Author | P0 |
| US-008 | Admin: Rich Editor and Publish Workflow | Author | P0 |
| US-009 | Admin: Comment Moderation | Author | P1 |

## Open Questions for Architect

1. Document ingestion pipeline must be extensible for future agentic AI chat — what storage and extraction layer supports this constraint?
2. Search implementation: full-text search (PostgreSQL tsvector, SQLite FTS5) vs external service (Meilisearch) vs future semantic search? Must be extensible.
3. Reaction session token mechanism — browser localStorage UUID vs signed cookie? Must not store PII. Must survive page reload.
4. Comment identity: author reply stored as is_author=true flag on comment record or separate replies table? Threading max 1 level.
5. Quarter theme title: stored as a separate quarters table or as metadata on articles?
6. Audit log for comment moderation actions — same DB table or separate log?
7. Rich text editor library — TipTap, ProseMirror, or Quill? Must support code blocks and be keyboard accessible.
8. PDF/DOCX extraction library — Apache POI (DOCX), pdfminer/pypdf (PDF), or managed service? Must be extensible for future AI transformation.
9. File storage during transformation — local disk or object storage (S3/R2)?
10. How is "Most Popular" reaction count maintained — computed on read or denormalised counter updated on each reaction change?

## Open Questions for Designer

1. Home page: two-zone layout (Follower zone: Latest + Picks up top; Practitioner zone: Popular below) — does it feel coherent or split?
2. Quarterly archive: accordion expand-in-place vs dedicated quarter page?
3. Article page: ToC placement (left sidebar, right sidebar, or floating); related articles (inline vs footer list)
4. Comment and reaction placement on article page — reading flow before engagement zone
5. Admin upload "transformation in progress" state UX
6. Admin editor layout — full-screen distraction-free vs split preview vs sidebar metadata panel
7. Admin moderation panel — full list with inline actions vs detail drawer per comment
8. GDPR consent notice on comment form — inline above submit vs modal on first attempt
9. Search bar placement — global nav header vs dedicated search page vs home page hero

## Next Step

Hand this epic to `/application-architect` to resolve the 10 open architecture questions and define the technical stack, data model, and ingestion pipeline shape.
