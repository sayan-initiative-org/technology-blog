# Humanization Checklist — Quick Reference

Use this as a rapid self-edit pass before delivering any blog post. Think of it as a
"de-robotification" scan.

---

## Phase 1: Search-and-Destroy (AI-isms to Eliminate)

These phrases are fingerprints of AI-generated content. Find them. Kill them. Replace them
with something that sounds like a person talking.

### Opening Killers
| AI Pattern | Why It's Bad | Human Alternative |
|------------|-------------|-------------------|
| "In today's fast-paced world..." | Every AI article starts this way | Start with a specific story, stat, or provocative claim |
| "In the ever-evolving landscape of..." | Vague + cliché | Name the specific change: "Since GPT-4 launched in March 2023..." |
| "Have you ever wondered...?" | Fake intimacy, nobody wonders about your topic on cue | State the insight directly |
| "X is a crucial/vital/essential aspect of Y" | Tells the reader what to feel instead of showing | Show why it matters with a consequence or story |
| "[Topic] has become increasingly important" | Says nothing specific | Name the trigger event that made it important |

### Transition Killers
| AI Pattern | Human Alternative |
|------------|-------------------|
| "Furthermore" | "And here's the kicker" / "On top of that" / just start the next sentence |
| "Moreover" | "What's worse" / "Better yet" / delete entirely |
| "Additionally" | "Also" / "Plus" / "There's more" / just continue |
| "It is worth noting that" | "Worth flagging:" / "Here's what most people miss:" / delete |
| "In order to" | "To" (always — "in order to" adds zero meaning) |
| "It's important to understand that" | Just state the thing. The reader will decide if it's important. |
| "When it comes to X" | "With X" / "For X" / just start talking about X |

### Word-Level Killers
| AI Word | Human Word |
|---------|-----------|
| Utilize | Use |
| Leverage (as verb) | Use, apply, build on |
| Harness | Use, tap into |
| Navigate (metaphorical) | Deal with, figure out, handle |
| Landscape | Market, space, world, field |
| Delve, dive deep | Explore, look at, dig into |
| Embark on a journey | Start, begin |
| Myriad | Many, tons of, a whole range of |
| Plethora | A lot of, plenty of |
| Paradigm shift | Big change, sea change, turning point |
| Seamless, seamlessly | Smooth, easy, without friction |
| Robust | Strong, solid, reliable |
| Cutting-edge | New, latest, advanced |
| Game-changer | (be specific about what changed and why) |
| Synergy | (describe the actual benefit) |

### Punctuation Killers (the 2026 AI fingerprint)

The em-dash (`—`) and the hyphen-as-separator (` - `) are now the single loudest AI tell.
Strip every one. Compound words (`open-source`, `well-known`, `research-based`) keep
their hyphens; only the dash-as-clause-separator habit gets killed.

| AI Pattern | Human Replacement |
|------------|-------------------|
| "It's fast — and cheap." | "It's fast, and cheap." or "It's fast. Also cheap." |
| "Three things matter — speed, cost, trust." | "Three things matter: speed, cost, trust." |
| "RAG is overhyped — most apps don't need it." | "RAG is overhyped: most apps don't need it." |
| "He shipped it — eventually." | "He shipped it, eventually." |
| "The point — and this matters — is X." | "The point (and this matters) is X." |
| "Two options exist — A and B." | "Two options exist: A and B." |

**Self-check**: search the draft for `—` and ` - `. Both counts must be zero before
delivery. Hyphens *inside* compound words are fine (`AI-generated`, `cross-checked`).

---

## Phase 2: Rhythm Check

### Paragraph Length Variation
Scan the post visually. If paragraphs look like uniform blocks:
- Break one long paragraph into two
- Combine two short paragraphs into one
- Insert a one-sentence paragraph for emphasis
- Add a fragment. Like this.

### Sentence Length Variation
Read any paragraph aloud. If every sentence feels the same length:
- Add one very short sentence (3–7 words)
- Let one sentence run long with a couple of clauses connected by dashes — like this one,
  which wanders a bit before arriving at its point
- Use a rhetorical question to break monotony

### The "Three in a Row" Rule
If three consecutive paragraphs follow the same structure (topic sentence → explanation →
example → transition), rewrite the middle one. Break the pattern with a question, a metaphor,
a very short paragraph, or an aside.

---

## Phase 3: Voice Injection

### Add at Least One of Each Per 500 Words:
- [ ] **A specific opinion**: "I think X is overrated because..." / "The best approach, in
  my experience, is..."
- [ ] **An unexpected comparison**: Connect the topic to something from a different domain
- [ ] **A moment of honesty**: "This part gets confusing" / "Full disclosure: I used to
  think the opposite"
- [ ] **A concrete detail**: A number, a name, a date, a place — something that anchors
  the writing in reality

### Personality Signals (Use Sparingly, But Use Them):
- Parenthetical asides (like this one — they feel conversational)
- Self-interruption: "Actually, let me back up."
- Direct reader address: "You're probably thinking..."
- Light humor or irony (never forced — if it doesn't come naturally, skip it)
- Cultural references that your audience will recognize

---

## Phase 4: Structural Humanity

### Heading Check
Swap any generic heading for one with personality:

| Generic | Human |
|---------|-------|
| "Benefits of X" | "Why X Actually Matters (And When It Doesn't)" |
| "How to Do X" | "The No-BS Guide to X" |
| "Common Mistakes" | "Where Most People Go Wrong" |
| "Conclusion" | "So What Now?" / "The Bottom Line" / (or just don't label the conclusion) |

### Opening and Closing Check
- **Opening**: Does it start with a story, a surprising stat, or a bold claim? If it starts
  with context-setting or definitions, rewrite it.
- **Closing**: Does it look forward or ask a question? If it summarizes what was already said,
  rewrite it. The reader doesn't need a recap — they just read the thing.

---

## Phase 4.5: Research and Citation Audit

Before any post leaves the workshop, run this pass. Trust is destroyed once and earned
slowly; bad citations are the fastest way to lose a reader.

### Claim Inventory
List every factual claim in the draft (statistics, dates, named studies, vendor
behavior, benchmark results, regulator actions). For each:

- [ ] Is there a **primary source** linked? (paper, official changelog, dataset, filing,
  original announcement)
- [ ] Is the **date** of the source visible to the reader? (e.g. "in a March 2025 paper")
- [ ] Is the **methodology or sample** mentioned when the number is contestable?
  ("on HumanEval, n=164 problems" beats "in benchmarks")
- [ ] Has the URL been **verified live** with WebFetch in this session?
- [ ] If the claim is **surprising, contested, or load-bearing**, is there a second
  independent source confirming it?

### Source Quality Ladder (prefer higher tiers)

1. Peer-reviewed paper, original dataset, official spec, regulator filing.
2. Vendor's own changelog, release notes, or engineering blog (when it's about their
   product).
3. Reputable journalism with named reporter and primary-source links (Reuters, FT, AP,
   The Information, Bloomberg, Ars Technica, etc.).
4. Industry analyst reports with methodology disclosed (Gartner, IDC, Stack Overflow
   Developer Survey).
5. Practitioner blog posts with reproducible setups or shared code.
6. Aggregator summaries (use only as a way to find tier 1–4 sources, never as the cite).

If the only available source is tier 6, either find a better one or remove the claim.

### Recency Check

For domains that move fast (LLMs, AI tooling, browser APIs, regulation, market data):

- Source older than **18 months**? Flag explicitly: "as of late 2024" or "this may have
  changed." Look for an update.
- Source older than **3 years** in a fast domain? Default position: replace. Quote it
  only when it's the canonical reference (e.g. the original Transformer paper).

### References Section

Long-form posts (Workflow 0 and 1) end with a numbered references section:

```
## References

1. Author/Org. *Title*. Publication, YYYY-MM-DD. <URL> (accessed 2026-05-09).
2. ...
```

Inline links in the body are fine and encouraged. The end-of-post list exists so the
reader can audit the full chain in one place.

---

## Phase 5: Final "Humanity Scan"

Read the first three sentences aloud. Then ask yourself:

1. Could a smart human have written this in one draft? If it sounds too polished, too balanced,
   too comprehensive — it sounds AI-generated. Add some rough edges.
2. Does it have a personality I could describe in three words? If not, the voice is too neutral.
3. Would I share this with a friend? Not "would I publish this" — would I actively send it
   to someone? If not, it's not interesting enough.
