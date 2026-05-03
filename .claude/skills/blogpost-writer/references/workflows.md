# Workflows — Detailed Steps

## Workflow 0: Template-Driven Interactive Authoring (DEFAULT for new posts)

Templates live at `/Users/sayan/Projects/technology-blog/blogs/templates/`.

1. **Discover templates.** Glob `blogs/templates/*.md`.
   - **Zero templates** → tell user the folder is empty. Stop.
   - **One template** → state filename + section list in one line, then proceed.
   - **Multiple templates** → list filenames + one-line summary each. Ask user to pick.

2. **Lock the structure.** Parse the chosen template's headings (`#`/`##`/`###`) into an
   ordered list. The blog must use exactly these sections, in this order, with the same
   heading levels. No extras, no skips, no reorders.

3. **Gather inputs once** in a single short turn: topic, audience, goal, tone, length,
   and writing pattern (see `writing-patterns.md`).

4. **Write section by section, interactively.** For each section:
   - Ask 1–3 targeted questions to elicit specifics (anecdotes, data, angle).
   - Don't draft until the user answers.
   - Draft only that one section, using the exact heading from the template.
   - Stop. Wait for approval/edit/rewrite before continuing.
   - Keep prose section-scoped — don't pre-write later sections.

5. **Output format.** Each section is a markdown fragment ready to paste under the matching
   template heading. Preserve heading text and level verbatim. Standard markdown only.

6. **Final assembly.** When all sections approved, on request output the full assembled
   post + metadata (title options, meta description, tags, reading time).

7. Apply Humanization Principles + chosen Writing Pattern throughout.

## Workflow 1: Writing from Scratch (no template)

1. **Gather inputs**: topic, audience, goal, tone, length, specific angles/data.
2. **Research & angle**: dominant narrative; contrarian or under-explored angle; 2–3
   concrete data points or anecdotes.
3. **Draft**:
   - Hook with curiosity or stakes — never "In today's [anything]…"
   - Inverted pyramid: lead with the most interesting insight.
   - Vary paragraph length aggressively.
   - One anecdote/analogy/real-talk moment per ~500 words.
   - Subheadings should be interesting, not descriptive.
   - Close forward-looking — not a summary.
4. **Self-edit pass**: see `humanization-checklist.md`.
5. **Deliver with metadata**: 2–3 title options (SEO / curiosity / direct), meta description
   (≤155 chars), tags, reading time.

## Workflow 2: Humanizing Existing Content

1. **Diagnose**: uniform paragraphs, hedge-heavy language, missing POV, generic examples,
   over-signposted transitions, no humor/metaphor, bullet-point-itis.
2. **Rewrite with surgical intent**: replace generic examples with specific ones; inject
   author voice; vary rhythm; one unexpected metaphor per section; cut ≥30% of transitional
   phrases.
3. **Show the diff**: briefly explain what changed and why so the user learns the pattern.

## Gap Analysis (single post)

1. Completeness scan — top 3–5 unanswered questions.
2. Audience alignment — depth right? assumed-knowledge gaps?
3. Competitive comparison — what do top-ranking pieces cover that this doesn't?
4. Engagement gaps — dense paragraphs, repeated points, missing examples, no "so what?"
5. SEO gaps — keywords, internal links, meta description, snippet formatting.

## Gap Analysis (content library)

1. Topic coverage map.
2. Funnel alignment (awareness → consideration → decision).
3. Format diversity.
4. Freshness / outdated claims.
5. Internal linking / topic clusters.
6. Competitor delta.

Output as prioritized action list with effort/impact ratings.
