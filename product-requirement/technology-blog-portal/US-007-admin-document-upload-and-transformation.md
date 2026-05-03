# US-007 — Admin: Document Upload and Transformation

**Epic:** technology-blog-portal
**Priority:** P0
**Persona:** Author (Sayan)

## Story Statement

**As the** author
**I want** to upload a PDF or DOCX file and have it automatically transformed into a structured blog post draft
**So that** I can publish from documents I have written in other tools with minimal manual reformatting

## Context

Upload triggers automatic transformation with no manual trigger required. The author reviews the output in the rich editor (US-008) before publishing. Files are stored outside the public webroot using server-generated UUID filenames — the original filename is never used in the storage path. The original file is retained until the article is published or discarded, then deleted. The document ingestion pipeline must be designed with extensibility for a future AI transformation layer.

## Acceptance Criteria

### Scenario 1 — Happy: upload and transform succeeds
**Given** the author uploads a valid PDF or DOCX file of 25 MB or less via the admin upload interface
**When** the upload completes
**Then** transformation begins automatically; the author sees a progress indicator; within 60 seconds the author is redirected to the rich editor (US-008) with the extracted content pre-populated as a draft

### Scenario 2 — Error: file too large
**Given** the author selects a file exceeding 25 MB for upload
**When** the file is selected
**Then** the upload is rejected client-side before any data is transmitted with the message "File must be under 25 MB"

### Scenario 3 — Error: unsupported file type
**Given** the author selects a file with an extension other than .pdf or .docx
**When** the file is selected
**Then** the upload is rejected client-side with the message "Only PDF and DOCX files are supported"

### Scenario 4 — Error: transformation fails
**Given** a valid file is uploaded but transformation fails (e.g. corrupted file, extraction error)
**When** the transformation process errors
**Then** the author sees the message "Transformation failed — the file may be corrupted or unsupported. Try exporting a fresh copy." with an option to retry or upload a different file; the failed upload file is deleted from storage

### Scenario 5 — Happy: draft content pre-populated
**Given** the transformation succeeds
**When** the author is redirected to the editor
**Then** the draft contains: extracted title (from the document heading or the filename if no heading found), extracted body paragraphs with best-effort heading structure preserved, a blank summary field that the author must fill before publishing, and the source filename noted for reference

## Behavioral Contract

**Inputs:**
- File: PDF or DOCX format, 25 MB maximum
- Uploaded by authenticated admin user only

**Outputs:**
- Draft article record with extracted content
- Redirect to the rich editor (US-008)

**Side effects:**
- File stored securely outside the public webroot using a server-generated UUID as the storage filename
- Transformation job executed
- Original file retained until the article is published or discarded, then permanently deleted

## Non-Functional Requirements

| Attribute | Requirement |
|-----------|-------------|
| Performance | Upload acknowledgement (progress indicator starts) within 2 s of file selection; transformation completes within 60 s for a 25 MB file |
| Security | Extension allowlist (pdf and docx only); server-side file signature validation using magic bytes in addition to extension check; filename replaced with server-generated UUID — original filename never used in storage path; file stored outside public webroot; 25 MB limit enforced server-side independently of client-side check; malicious macro and script content in DOCX stripped during extraction (OWASP File Upload Cheat Sheet) |
| Accessibility | WCAG 2.2 AA: upload progress communicated via ARIA live region; error messages linked to the upload control |
| Auth | Upload endpoint accessible only to authenticated admin session; unauthenticated requests return HTTP 401 |

## Out of Scope

- Bulk upload of multiple files
- Non-document file types (images, spreadsheets)
- Automatic publish without author review

## Dependencies

- US-008: the editor receives the pre-populated draft produced by this story
- Admin authentication: assumed to be pre-existing single-user auth; out of scope for this epic

## Open Questions

**For architect:** Which library handles PDF extraction (pdfminer, pypdf, or managed service) and DOCX extraction (Apache POI or python-docx)? The choice must be extensible for a future AI transformation layer. Where is the file stored during transformation — local disk or object storage (S3/R2)?
