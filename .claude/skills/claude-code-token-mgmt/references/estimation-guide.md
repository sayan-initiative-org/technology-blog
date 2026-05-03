# Token Estimation Guide

Detailed methodology for estimating token consumption in Claude Code sessions.

---

## Core formula

Claude uses Byte Pair Encoding (BPE) tokenization. There is no public tokenizer
for Claude, so estimation uses character-based heuristics:

| Content type        | Formula        | Accuracy  |
|---------------------|----------------|-----------|
| English prose       | `chars / 4`    | ±10–15%   |
| Source code         | `chars / 3.5`  | ±15–20%   |
| JSON / YAML         | `chars / 3.2`  | ±15–20%   |
| Minified JS/CSS     | `chars / 2.8`  | ±20–25%   |
| Mixed files         | Per-section sum| ±15%      |

---

## Why code tokenizes differently

Code contains more non-alphabetic characters — brackets, semicolons, operators,
indentation. These often tokenize as single tokens despite being 1–3 characters,
making code slightly more expensive per character than prose.

---

## Practical estimation steps

1. Get the character count of the content
2. Identify the dominant content type
3. Apply the formula
4. Add 10% buffer for safety margin
5. Classify using the threshold table

```python
def estimate_tokens(text: str, content_type: str = "prose") -> int:
    char_count = len(text)
    divisors = {
        "prose": 4.0,
        "code": 3.5,
        "json": 3.2,
        "yaml": 3.2,
        "mixed": 3.7,
    }
    divisor = divisors.get(content_type, 4.0)
    estimate = char_count / divisor
    return int(estimate * 1.1)  # 10% safety buffer
```

---

## Component cost examples (real-world calibration)

| Content                              | Chars   | Est. tokens |
|--------------------------------------|---------|-------------|
| Lean CLAUDE.md (200 words)           | ~1,200  | ~300        |
| Verbose CLAUDE.md (600 words)        | ~3,600  | ~900        |
| Single slash command file            | ~800    | ~200        |
| 100-line Python function             | ~2,800  | ~800        |
| 300-line Python module               | ~8,400  | ~2,400      |
| One back-and-forth turn (user+reply) | ~1,600  | ~400        |
| 20 accumulated turns                 | ~32,000 | ~8,000      |

---

## Exact counting with the Anthropic API

For precise measurement in development scripts:

```python
import anthropic

client = anthropic.Anthropic()

def count_tokens(text: str, model: str = "claude-sonnet-4-6") -> int:
    response = client.messages.count_tokens(
        model=model,
        messages=[{"role": "user", "content": text}]
    )
    return response.input_tokens

# Example
with open("CLAUDE.md", "r") as f:
    content = f.read()

print(f"CLAUDE.md: {count_tokens(content)} tokens")
```

This uses `POST /v1/messages/count_tokens` and counts accurately without
generating any output tokens.

---

## Context window reference

| Model             | Context window  | Practical working budget |
|-------------------|-----------------|--------------------------|
| claude-sonnet-4-6 | 200,000 tokens  | ~150,000 (leave headroom)|
| claude-opus-4-6   | 200,000 tokens  | ~150,000                 |

The practical budget accounts for output token space and model overhead.
For multi-turn sessions, treat 100,000 tokens as a soft ceiling before
running `/compact`.
