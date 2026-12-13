#!/usr/bin/env python3
with open('/workspace/repos/bitshares-core/libraries/net/node.cpp', 'r') as f:
    content = f.read()

# Fix 1: Signature validation block
old = '''          // Try to recover public key from signature (works for classical secp256k1)
          // For ML-DSA-87 hybrid signatures, verify against node_public_key instead
          if (hello_message_received.signed_signature.which() == 0)
          {
             auto& compact_sig = hello_message_received.signed_signature.get< fc::ecc::compact_signature >();
             expected_node_public_key = fc::ecc::public_key( compact_sig, shared_secret_encoder.result(), false );
          }
          else if (hello_message_received.signed_signature.which() == 1)
          {
             auto& hybrid_sig = hello_message_received.signed_signature.get< fc::hybrid_signature >();
             // Extract classical signature from hybrid for verification
             auto classical_sig = hybrid_sig.classical_signature();
             fc::ecc::compact_signature compact_sig;
              memcpy(compact_sig.data(), classical_sig.data(), 65);
              expected_node_public_key = fc::ecc::public_key( compact_sig,
                                                             shared_secret_encoder.result(), false );
          }
       }
       catch( const fc::exception& e )
       {
          wlog( "Error when validating signature in hello message from peer ${peer}: ${e}",
                ("peer", remote_endpoint)("e", e.to_detail_string()) );
       }'''

new = '''          // Try to recover public key from signature (classical secp256k1 compact signature)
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

content = content.replace(old, new)

# Fix send_hello_message - generate_hello_user_data call with empty string
content = content.replace(
    'fc::raw::pack( transcript_encoder, generate_hello_user_data( "" ) );',
    'fc::raw::pack( transcript_encoder, generate_hello_user_data( std::string() ) );'
)

# Fix hello.pq_transcript_signature assignment
old_hello_assign = '''         auto pq_sig = _node_configuration.pq_signing_key->sign(
            std::vector<char>( transcript_hash.data(), transcript_hash.data() + 48 ) );
         hello.pq_transcript_signature = fc::to_base58( pq_sig );
      }'''

new_hello_assign = '''         auto pq_sig = _node_configuration.pq_signing_key->sign(
            std::vector<char>( transcript_hash.data(), transcript_hash.data() + 48 ) );
         // Store PQ transcript signature in user_data (since hello_message no longer has pq_transcript_signature field)
         auto user_data = generate_hello_user_data( fc::to_base58( pq_sig ) );
         hello = hello_message(_user_agent_string,
                           core_protocol_version,
                           inbound_address,
                           inbound_port,
                           outbound_port,
                           _node_public_key,
                           signature,
                           _chain_id,
                           user_data);
      }'''

content = content.replace(old_hello_assign, new_hello_assign)

with open('/workspace/repos/bitshares-core/libraries/net/node.cpp', 'w') as f:
    f.write(content)

print("Done!")