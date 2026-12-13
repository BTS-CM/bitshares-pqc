#!/usr/bin/env python3

with open('/workspace/repos/bitshares-core/libraries/net/node.cpp', 'r') as f:
    lines = f.readlines()

# Find and remove the duplicate catch block and the else block
# The duplicate starts at "            catch( const fc::exception& e )" after the first catch block
# and ends at the "      }" before "// this already_connected check"

new_lines = []
i = 0
skip = False
while i < len(lines):
    line = lines[i]
    # Check for the duplicate catch block
    if '            catch( const fc::exception& e )' in line and i > 1620:
        # Check if this is the duplicate (after the first catch block)
        if 'Failed to verify PQ transcript signature' in lines[i+2]:
            # Skip this catch block and the following else block
            skip = True
            # Skip until we find the closing braces
            while i < len(lines) and not ('      }' in lines[i] and '      }' in lines[i+1]):
                i += 1
            # Skip the two closing braces
            i += 2
            continue
    if not skip:
        new_lines.append(line)
    i += 1

with open('/workspace/repos/bitshares-core/libraries/net/node.cpp', 'w') as f:
    f.writelines(new_lines)

print("Done!")