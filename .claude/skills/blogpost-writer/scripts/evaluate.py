#!/usr/bin/env python3
"""
Blog Post Evaluation Scorer

Computes weighted overall scores from dimension ratings and generates
a formatted evaluation report. Can be used standalone or imported.

Usage:
    python evaluate.py --scores '{"hook":7,"voice":8,"depth":6,"structure":7,"specificity":5,"value":7,"seo":4,"technical":8}'
    python evaluate.py --interactive
    python evaluate.py --json-file scores.json
"""

import json
import sys
import argparse
from datetime import datetime

DIMENSIONS = {
    "hook":        {"label": "Hook & Opening",       "weight": 0.12},
    "voice":       {"label": "Human Voice",          "weight": 0.15},
    "depth":       {"label": "Depth & Insight",      "weight": 0.18},
    "structure":   {"label": "Structure & Flow",     "weight": 0.12},
    "specificity": {"label": "Specificity",          "weight": 0.13},
    "value":       {"label": "Reader Value",         "weight": 0.15},
    "seo":         {"label": "SEO & Discoverability","weight": 0.08},
    "technical":   {"label": "Technical Execution",  "weight": 0.07},
}

SCORE_LABELS = {
    (9.0, 10.0): ("Exceptional", "Publish immediately. Share widely. Top-tier content."),
    (7.5, 8.99): ("Strong", "Publish-ready with minor tweaks. Above average."),
    (6.0, 7.49): ("Solid", "Good foundation but needs targeted improvements to stand out."),
    (4.5, 5.99): ("Average", "Gets the job done but won't differentiate. Room to grow."),
    (3.0, 4.49): ("Below Average", "Needs substantial revision. Multiple dimensions weak."),
    (1.0, 2.99): ("Needs Rethinking", "Fundamental issues. Consider starting fresh."),
}


def compute_weighted_score(scores: dict) -> float:
    """Compute weighted overall score from dimension scores."""
    total = 0.0
    for key, config in DIMENSIONS.items():
        score = scores.get(key, 0)
        if not (1 <= score <= 10):
            raise ValueError(f"Score for '{key}' must be between 1 and 10, got {score}")
        total += score * config["weight"]
    return round(total, 1)


def get_score_label(overall: float) -> tuple:
    """Return (label, description) for an overall score."""
    for (low, high), (label, desc) in SCORE_LABELS.items():
        if low <= overall <= high:
            return label, desc
    return "Unrated", "Score out of expected range."


def identify_strengths_and_gaps(scores: dict) -> tuple:
    """Return sorted lists of (dimension_label, score) for strengths and gaps."""
    scored = [(DIMENSIONS[k]["label"], v) for k, v in scores.items()]
    sorted_scores = sorted(scored, key=lambda x: x[1], reverse=True)
    strengths = sorted_scores[:3]
    gaps = sorted(scored, key=lambda x: x[1])[:3]
    return strengths, gaps


def generate_report(scores: dict, title: str = "Untitled Post") -> str:
    """Generate a formatted markdown evaluation report."""
    overall = compute_weighted_score(scores)
    label, description = get_score_label(overall)
    strengths, gaps = identify_strengths_and_gaps(scores)

    lines = []
    lines.append(f"# Blog Post Evaluation: {title}")
    lines.append(f"")
    lines.append(f"**Overall Score: {overall} / 10 — {label}**")
    lines.append(f"")
    lines.append(f"> {description}")
    lines.append(f"")
    lines.append(f"## Dimension Breakdown")
    lines.append(f"")
    lines.append(f"| Dimension | Score | Weight | Weighted |")
    lines.append(f"|-----------|-------|--------|----------|")

    for key, config in DIMENSIONS.items():
        score = scores[key]
        weighted = round(score * config["weight"], 2)
        bar = "█" * score + "░" * (10 - score)
        lines.append(f"| {config['label']} | {bar} {score}/10 | {int(config['weight']*100)}% | {weighted} |")

    lines.append(f"")
    lines.append(f"## Top Strengths")
    lines.append(f"")
    for i, (dim, score) in enumerate(strengths, 1):
        lines.append(f"{i}. **{dim}** ({score}/10)")

    lines.append(f"")
    lines.append(f"## Priority Gaps (Improve These First)")
    lines.append(f"")
    for i, (dim, score) in enumerate(gaps, 1):
        lines.append(f"{i}. **{dim}** ({score}/10)")

    lines.append(f"")
    lines.append(f"---")
    lines.append(f"*Evaluated: {datetime.now().strftime('%Y-%m-%d %H:%M')}*")

    return "\n".join(lines)


def interactive_mode():
    """Run interactive scoring session."""
    print("\n📝 Blog Post Evaluation — Interactive Scorer\n")
    title = input("Post title (or press Enter for 'Untitled'): ").strip() or "Untitled Post"
    print()

    scores = {}
    for key, config in DIMENSIONS.items():
        while True:
            try:
                val = int(input(f"  {config['label']} (1-10): "))
                if 1 <= val <= 10:
                    scores[key] = val
                    break
                print("    Please enter a number between 1 and 10.")
            except ValueError:
                print("    Please enter a valid number.")

    report = generate_report(scores, title)
    print("\n" + "=" * 60)
    print(report)

    # Save report
    filename = f"evaluation_{title.lower().replace(' ', '_')[:30]}.md"
    with open(filename, "w") as f:
        f.write(report)
    print(f"\n💾 Report saved to: {filename}")


def main():
    parser = argparse.ArgumentParser(description="Blog Post Evaluation Scorer")
    parser.add_argument("--scores", type=str, help="JSON string of dimension scores")
    parser.add_argument("--json-file", type=str, help="Path to JSON file with scores")
    parser.add_argument("--interactive", action="store_true", help="Run interactive mode")
    parser.add_argument("--title", type=str, default="Untitled Post", help="Post title")

    args = parser.parse_args()

    if args.interactive:
        interactive_mode()
    elif args.scores:
        scores = json.loads(args.scores)
        report = generate_report(scores, args.title)
        print(report)
    elif args.json_file:
        with open(args.json_file) as f:
            data = json.load(f)
        scores = data.get("scores", data)
        title = data.get("title", args.title)
        report = generate_report(scores, title)
        print(report)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
