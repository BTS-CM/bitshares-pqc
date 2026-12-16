#!/usr/bin/env python3
"""Clean up Arena R6-SC-01 duplicate and mark resolved."""

with open('/workspace/TODO.md', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Find all R6-SC-01 lines
r6_lines = []
for i, line in enumerate(lines, 1):
    if 'Arena R6-SC-01' in line:
        r6_lines.append((i, line))

print("R6-SC-01 entries:")
for idx, line in r6_lines:
    print(f"  Line {idx}: {'RESOLVED' if '- [x]' in line else 'OPEN'} - {line[:100]}...")

# Remove line 721 (duplicate open entry without investigation notes, 1-based)
# Keep line 720 (open with investigation notes) and line 722 (resolved)
# Since 722 is already resolved with full details, remove 720 and 721, keep 722
# Actually, let's just remove 721 (the pure duplicate) and mark 720 as resolved

lines_to_remove = {721}  # Remove the duplicate without investigation notes

new_lines = []
for i, line in enumerate(lines, 1):
    if i not in lines_to_remove:
        new_lines.append(line)
    else:
        print(f"Removing line {i}")

with open('/workspace/TODO.md', 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print(f"Removed 1 duplicate line. File went from {len(lines)} to {len(new_lines)} lines.")