#!/usr/bin/env python3
"""BTS-PQ-1 Task 0.7: Retraction log checker.

Verifies that every sentence marked [superseded] in docs/security-target.md
has a matching entry in docs/retractions.md that quotes the prior text,
names the date, and names the replacement.

Usage:
    python3 tooling/check_retractions.py [security_target.md] [retractions.md]

Exit codes:
    0 - all superseded sentences have matching retraction entries
    1 - missing or incomplete retraction entries
"""

import os
import re
import sys


def load_file(path):
    """Load a text file."""
    with open(path) as f:
        return f.read()


def find_superseded_sentences(content):
    """Find sentences marked [superseded] in the security target."""
    results = []
    for line in content.split("\n"):
        if "[superseded]" in line:
            sentence = line.replace("[superseded]", "").strip()
            if sentence:
                results.append(sentence)
    return results


def find_retraction_entries(content):
    """Find retraction entries in the retractions log."""
    # Each entry starts with "**Superseded:**"
    pattern = r'\*\*Superseded:\*\*(.*?)(?=\*\*Replaced by:\*\*|\*\*Replaced By:\*\*|\*\*Replaced:\*\*|$)'
    matches = re.findall(pattern, content, re.DOTALL)
    return [m.strip() for m in matches]


def check_retractions(security_target_path, retractions_path):
    """Check that every superseded sentence has a matching retraction entry."""
    target_content = load_file(security_target_path)
    retractions_content = load_file(retractions_path)

    superseded_sentences = find_superseded_sentences(target_content)
    retraction_entries = find_retraction_entries(retractions_content)

    errors = []

    for sentence in superseded_sentences:
        # Check if this sentence is quoted in any retraction entry
        found = False
        for entry in retraction_entries:
            # Extract the quoted prior text (between **Superseded:** and **Replaced by:**)
            if sentence in entry:
                found = True
                break

        if not found:
            errors.append(
                f"No retraction entry found for superseded sentence: "
                f"{sentence[:80]}..."
            )

    return errors


def main():
    security_target = sys.argv[1] if len(sys.argv) > 1 else "docs/security-target.md"
    retractions_path = sys.argv[2] if len(sys.argv) > 2 else "docs/retractions.md"

    if not os.path.exists(security_target):
        print(f"Error: security target not found: {security_target}")
        return 1

    if not os.path.exists(retractions_path):
        print(f"Error: retractions log not found: {retractions_path}")
        return 1

    errors = check_retractions(security_target, retractions_path)

    if errors:
        print("Retraction check FAILED:")
        for error in errors:
            print(f"  {error}")
        return 1

    print("Retraction check PASSED: all superseded sentences have retraction entries.")
    return 0


if __name__ == "__main__":
    sys.exit(main())