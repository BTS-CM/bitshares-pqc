#!/usr/bin/env python3
with open('/workspace/repos/bitshares-core/libraries/net/node.cpp', 'r') as f:
    lines = f.readlines()

# Find the line with "   }" followed by blank line then "void node_impl::on_connection_accepted_message"
for i, line in enumerate(lines):
    if line.strip() == '}' and i+2 < len(lines):
        if lines[i+1].strip() == '' and 'on_connection_accepted_message' in lines[i+2]:
            # Insert catch block before the closing brace of on_hello_message
            catch_block = [
                '       }\n',
                '       catch( const fc::exception& e )\n',
                '      {\n',
                '         wlog( "Error when validating PQ transcript signature in hello message from peer ${peer}: ${e}",\n',
                '               ("peer", remote_endpoint)("e", e.to_detail_string()) );\n',
                '      }\n',
                '    }\n',
            ]
            # Replace the '}' line and the blank line with the catch block + '}' + blank line
            lines[i:i+2] = catch_block + ['\n']
            break

with open('/workspace/repos/bitshares-core/libraries/net/node.cpp', 'w') as f:
    f.writelines(lines)

print("Done!")