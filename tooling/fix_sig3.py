#!/usr/bin/env python3

with open('/workspace/repos/bitshares-core/libraries/net/node.cpp', 'r') as f:
    lines = f.readlines()

# Find the start and end of the block to replace
start_idx = None
end_idx = None

for i, line in enumerate(lines):
    if '// Try to recover public key from signature (works for classical secp256k1)' in line:
        start_idx = i
    if start_idx is not None and '       }' in line and '      catch( const fc::exception& e )' in lines[i+1]:
        end_idx = i
        break

if start_idx is not None and end_idx is not None:
    print(f"Found block from line {start_idx} to {end_idx}")
    
    # Replace lines[start_idx:end_idx+1] with new code
    new_lines = [
        '         // Try to recover public key from signature (classical secp256k1 compact signature)\n',
        '         // hello_message now uses signed_shared_secret (compact_signature only) for legacy compatibility.\n',
        '         try\n',
        '         {\n',
        '            auto& compact_sig = hello_message_received.signed_shared_secret;\n',
        '            expected_node_public_key = fc::ecc::public_key( compact_sig, shared_secret_encoder.result(), false );\n',
        '         }\n',
        '         catch( const fc::exception& e )\n',
        '         {\n',
        '            wlog( "Error when validating signature in hello message from peer ${peer}: ${e}",\n',
        '                  ("peer", remote_endpoint)("e", e.to_detail_string()) );\n',
        '         }\n'
    ]
    
    # Replace
    lines[start_idx:end_idx+1] = new_lines
    
    with open('/workspace/repos/bitshares-core/libraries/net/node.cpp', 'w') as f:
        f.writelines(lines)
    
    print("Done!")
else:
    print("Block not found!")