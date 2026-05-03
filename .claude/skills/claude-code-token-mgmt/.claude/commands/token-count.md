# /token-count

Estimate the token count for a file or pasted text block.

## Usage

```
/token-count [file-path]
/token-count [paste text directly after the command]
```

## Behaviour

When invoked with a file path:
1. Read the file and determine its content type (prose, code, mixed)
2. Apply the estimation formula:
   - Prose / markdown: `chars / 4`
   - Code / JSON / YAML: `chars / 3.5`
   - Mixed: split by section, apply per-section, sum
3. Report: estimated tokens, classification, top cost-driving sections (if high)

When invoked with pasted text:
1. Treat the text as the input
2. Infer content type from the text itself
3. Apply the formula and report

## Output format

Always output:

```
File / input: [name or "(pasted text)"]
Characters:   [N]
Est. tokens:  [N]
Level:        Low | Medium | High | Very High
Note:         [one-line action if High or Very High]
```

## Thresholds

| Level     | Token range | Action                                   |
|-----------|-------------|------------------------------------------|
| Low       | 0 – 199     | No action                                |
| Medium    | 200 – 599   | Fine; trim if frequently loaded          |
| High      | 600 – 1199  | Flag top sections; consider splitting    |
| Very High | 1200+       | Optimize before loading; use /optimize-prompt |

## Accuracy note

Estimates are approximate (±15%). For exact counts in code, use:
```python
import anthropic
client = anthropic.Anthropic()
response = client.messages.count_tokens(
    model="claude-sonnet-4-6",
    messages=[{"role": "user", "content": your_text}]
)
print(response.input_tokens)
```
