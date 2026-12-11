#!/usr/bin/env python3
"""Deduplicate FIXME.md entries by issue ID.

Rules:
1. Same ID + same content -> keep first, remove rest (exact duplicate)
2. Same ID + different content -> add suffix (-a, -b, ...) to make unique
3. Never delete unresolved items
4. Preserve order and formatting
5. Only modify FIXME.md
"""

import re
import sys
from collections import Counter

FIXME_RE = re.compile(r"^(\[ \]|\[x\]) (FIXME-\S+) (.+)$")


def parse_entries(path):
    """Parse FIXME.md into a list of entries with their line ranges."""
    with open(path) as f:
        lines = f.readlines()

    entries = []
    i = 0
    while i < len(lines):
        line = lines[i]
        m = FIXME_RE.match(line.rstrip("\n"))
        if m:
            marker = m.group(1)
            issue_id = m.group(2)
            title = m.group(3)
            body_start = i + 1
            j = i + 1
            while j < len(lines) and (lines[j].startswith("    ") or lines[j].strip() == ""):
                j += 1
            body_lines = lines[body_start:j]
            full_text = "".join(lines[i:j])
            entries.append({
                "marker": marker,
                "issue_id": issue_id,
                "title": title,
                "body": body_lines,
                "start_line": i,
                "end_line": j,
                "full_text": full_text,
            })
            i = j
        else:
            i += 1
    return entries


def build_full_text(entry):
    """Rebuild full_text from entry fields."""
    lines = [f"{entry['marker']} {entry['issue_id']} {entry['title']}\n"]
    lines.extend(entry["body"])
    return "".join(lines)


def dedup(entries):
    """Deduplicate entries. Returns (new_entries, changes_log, removed_line_ranges)."""
    seen = {}  # issue_id -> list of titles seen
    new_entries = []
    changes = []
    removed_ranges = []  # (start, end) line ranges of removed entries
    suffix_counter = Counter()

    for entry in entries:
        issue_id = entry["issue_id"]
        title = entry["title"]

        if issue_id not in seen:
            seen[issue_id] = [title]
            new_entries.append(entry)
        else:
            if title in seen[issue_id]:
                changes.append(f"REMOVED exact duplicate: {issue_id} '{title[:70]}...'")
                removed_ranges.append((entry["start_line"], entry["end_line"]))
                continue
            else:
                suffix_counter[issue_id] += 1
                suffix = chr(ord("a") + suffix_counter[issue_id] - 1)
                new_id = f"{issue_id}-{suffix}"
                changes.append(f"RENUMBERED: {issue_id} -> {new_id} '{title[:70]}...'")
                entry["issue_id"] = new_id
                entry["full_text"] = build_full_text(entry)
                seen[issue_id].append(title)
                new_entries.append(entry)

    return new_entries, changes, removed_ranges


def write_deduped(new_entries, removed_ranges, path):
    """Write deduplicated entries back to the file."""
    with open(path) as f:
        lines = f.readlines()

    # Build set of all line indices belonging to kept entries
    kept_lines = set()
    entry_map = {}  # start_line -> entry

    for entry in new_entries:
        for ln in range(entry["start_line"], entry["end_line"]):
            kept_lines.add(ln)
        entry_map[entry["start_line"]] = entry

    # Build set of all line indices belonging to removed entries
    removed_lines = set()
    for start, end in removed_ranges:
        for ln in range(start, end):
            removed_lines.add(ln)

    output = []
    i = 0
    while i < len(lines):
        if i in entry_map:
            entry = entry_map[i]
            output.append(entry["full_text"])
            i = entry["end_line"]
        elif i in removed_lines:
            # Skip lines from removed entries
            i += 1
        elif i in kept_lines:
            # Body line of a kept entry - skip (it's included in full_text)
            i += 1
        else:
            output.append(lines[i])
            i += 1

    with open(path, "w") as f:
        f.writelines(output)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "FIXME.md"
    apply = len(sys.argv) > 2 and sys.argv[2] == "--apply"

    entries = parse_entries(path)
    print(f"Parsed {len(entries)} entries from {path}")

    new_entries, changes, removed_ranges = dedup(entries)
    print(f"After dedup: {len(new_entries)} entries ({len(entries) - len(new_entries)} removed)")
    print(f"Changes: {len(changes)}")
    for c in changes:
        print(f"  {c}")

    unique_ids = set(e["issue_id"] for e in new_entries)
    print(f"Unique issue IDs: {len(unique_ids)}")

    open_count = sum(1 for e in new_entries if e["marker"] == "[ ]")
    resolved_count = sum(1 for e in new_entries if e["marker"] == "[x]")
    print(f"Open: {open_count}, Resolved: {resolved_count}")

    if apply:
        write_deduped(new_entries, removed_ranges, path)
        print(f"\nApplied dedup to {path}")
    else:
        print("\nRun with --apply to modify FIXME.md")


if __name__ == "__main__":
    main()
