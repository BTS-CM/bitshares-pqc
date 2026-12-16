#!/usr/bin/env python3
"""Remove duplicate TODO lines that lack investigation notes."""

with open('/workspace/TODO.md', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Lines to remove (1-based): 627, 634, 639 - duplicates without investigation notes
# Remove from bottom to top to preserve line numbers
lines_to_remove = {639, 634, 627}

new_lines = []
for i, line in enumerate(lines, 1):
    if i not in lines_to_remove:
        new_lines.append(line)
    else:
        print(f"Removing line {i}: {line[:80]}...")

with open('/workspace/TODO.md', 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print(f"Removed {len(lines_to_remove)} duplicate lines. File went from {len(lines)} to {len(new_lines)} lines.")