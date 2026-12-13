#!/usr/bin/env python3
import re

with open('/workspace/repos/bitshares-core/libraries/net/node.cpp', 'r') as f:
    content = f.read()

# Use a more flexible regex that matches the actual content
pattern = re.compile(
    r'// Try to recover public key from signature \(works for classical secp256k1\)\s*\n'
    r'          // For ML-DSA-87 hybrid signatures, verify against node_public_key instead\n'
    r'          if \(hello_message_received\.signed_signature\.which\(\) == 0\)\n'
    r'          \{\n'
    r'             auto& compact_sig = hello_message_received\.signed_signature\.get< fc::ecc::compact_signature >\(\);\n'
    r'             expected_node_public_key = fc::ecc::public_key\( compact_sig, shared_secret_encoder\.result\(\), false \);\n'
    r'          \}\n'
    r'          else if \(hello_message_received\.signed_signature\.which\(\) == 1\)\n'
    r'          \{\n'
    r'             auto& hybrid_sig = hello_message_received\.signed_signature\.get< fc::hybrid_signature >\(\);\n'
    r'             // Extract classical signature from hybrid for verification\n'
    r'             auto classical_sig = hybrid_sig\.classical_signature\(\);\n'
    r'             fc::ecc::compact_signature compact_sig;\n'
    r'              memcpy\(compact_sig\.data\(\), classical_sig\.data\(\), 65\);\n'
    r'             expected_node_public_key = fc::ecc::public_key\( compact_sig,\n'
    r'                                                              shared_secret_encoder\.result\(\), false \);\n'
    r'          \}\n'
    r'       \}\n'
    r'       catch\( const fc::exception& e \)\n'
    r'       \{\n'
    r'          wlog\( "Error when validating signature in hello message from peer \$\{peer\}: \$\{e\}",\n'
    r'                \("peer", remote_endpoint\)\("e", e\.to_detail_string\(\) \)\);\n'
    r'       \}',
    re.DOTALL
)

replacement = '''          // Try to recover public key from signature (classical secp256k1 compact signature)
          // hello_message now uses signed_shared_secret (compact_signature only) for legacy compatibility.
          try
          {
             auto& compact_sig = hello_message_received.signed_shared_secret;
             expected_node_public_key = fc::ecc::public_key( compact_sig, shared_secret_encoder.result(), false );
          }
          catch( const fc::exception& e )
          {
             wlog( "Error when validating signature in hello message from peer ${peer}: ${e}",
                   ("peer", remote_endpoint)("e", e.to_detail_string()) );
          }'''

content = pattern.sub(replacement, content)

with open('/workspace/repos/bitshares-core/libraries/net/node.cpp', 'w') as f:
    f.write(content)

print("Done!")