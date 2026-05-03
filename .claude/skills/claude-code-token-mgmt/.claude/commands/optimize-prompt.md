# /optimize-prompt

Analyze and rewrite any instruction block, CLAUDE.md section, command file,
or prompt to reduce token consumption while preserving full behavioral intent.

## Usage

```
/optimize-prompt [file-path]
/optimize-prompt [paste instruction text directly]
```

## Optimization passes (apply in order)

### 1 — Filler removal
Delete phrases with no instruction value:
- "Please make sure to", "Always remember that", "It is important that"
- "Your job is to", "Note that", "As an AI", "Of course"
Replace with direct imperatives or remove entirely.

### 2 — Redundant rule merging
If two rules express the same constraint, keep the more specific one.

### 3 — Example compression
Keep at most two examples per concept. Summarize remaining examples as a
one-line pattern. Convert verbose before/after pairs to inline annotations.

### 4 — Prose → directive conversion
Rewrite narrative paragraphs as terse imperative bullet points.
Typical compression ratio: 40–60% token reduction.

### 5 — Meta-commentary removal
Delete: section headers that only restate section content, inline explanations
of why a rule exists, statements like "This is the most important step."

## What NOT to remove

- Domain-specific rules that change observable behavior
- Output format specifications (schema, length, structure)
- Hard constraints or safety guardrails
- Unique load-bearing terminology

## Output format

```
Before: [N] est. tokens
After:  [N] est. tokens
Saved:  [N] tokens ([X]%)

Changes made:
- [one-line per change]

--- OPTIMIZED TEXT ---
[full rewritten content]
```

## Reference

For before/after examples of each pass, read:
`references/optimization-rules.md`
