#!/usr/bin/env python3
with open('/workspace/repos/bitshares-core/libraries/net/node.cpp', 'r') as f:
    content = f.read()

# Fix 1: Remove the hybrid signature handling block (lines 1615-1624)
old_hybrid = '''          else if (hello_message_received.signed_signature.which() == 1)
          {
             auto& hybrid_sig = hello_message_received.signed_signature.get< fc::hybrid_signature >();
             // Extract classical signature from hybrid for verification
             auto classical_sig = hybrid_sig.classical_signature();
             fc::ecc::compact_signature compact_sig;
              memcpy(compact_sig.data(), classical_sig.data(), 65);
             expected_node_public_key = fc::ecc::public_key( compact_sig,
                                                             shared_secret_encoder.result(), false );
          }
       }'''

new_hybrid = ''''''

content = content.replace(old_hybrid, new_hybrid)

# Fix 2: generate_hello_user_data() call without argument
content = content.replace(
    'generate_hello_user_data()',
    'generate_hello_user_data( std::string() )'
)

# Fix 3: Also need to fix the generate_hello_user_data() call in the transcript packing for PQ signature
content = content.replace(
    'fc::raw::pack( transcript_encoder, generate_hello_user_data() );',
    'fc::raw::pack( transcript_encoder, generate_hello_user_data( std::string() ) );'
)

with open('/workspace/repos/bitshares-core/libraries/net/node.cpp', 'w') as f:
    f.write(content)

print("Done!")