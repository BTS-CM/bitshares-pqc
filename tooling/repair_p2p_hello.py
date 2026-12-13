#!/usr/bin/env python3
"""Repair BTS-PQ-1 P2P hello/handshake to the A3 D12 wire layout.

- hello_message keeps the upstream reflected field order and uses
  signed_shared_secret (compact_signature); PQ data moves into user_data
  under pq_memo_key / pq_identity_key / pq_transcript_sig.
- connection_accepted gains pq_identity_key; address_request carries the
  initiator-to-responder ML-KEM ciphertext (pq_kem_ct_to_responder).
- Bidirectional KEM: initiator hello (EK) -> responder conn_accepted (EK + ct)
  -> initiator address_request (ct) -> responder decapsulates.
- One transcript definition (SHA-384) shared by signer and verifier.

Run from anywhere. Every replacement is asserted to hit exactly once and the
script is idempotent-safe: re-running on an already patched tree fails loudly
instead of duplicating code.
"""

import pathlib
import sys

ROOT = pathlib.Path("/workspace/repos/bitshares-core")
NODE = ROOT / "libraries/net/node.cpp"
CORE_HPP = ROOT / "libraries/net/include/graphene/net/core_messages.hpp"
CORE_CPP = ROOT / "libraries/net/core_messages.cpp"
PEER_HPP = ROOT / "libraries/net/include/graphene/net/peer_connection.hpp"
NODE_IMPL = ROOT / "libraries/net/node_impl.hxx"


def replace_once(text, old, new, label):
    n = text.count(old)
    if n != 1:
        raise SystemExit(f"[{label}] expected 1 match, found {n}")
    return text.replace(old, new, 1)


def replace_between(text, start, end, new, label):
    if text.count(start) != 1:
        raise SystemExit(f"[{label}] start marker count {text.count(start)}")
    i = text.index(start)
    j = text.index(end, i)
    return text[:i] + new + text[j:]


# ---------------------------------------------------------------------------
# core_messages.hpp
# ---------------------------------------------------------------------------
hpp = CORE_HPP.read_text()
hpp = replace_once(
    hpp,
    """    // BTS-PQ-1 Task 3.2: P2P bidirectional KEM handshake
    // Receiver's PQ memo key (ML-KEM-1024 encapsulation key, base58)
    fc::optional< std::string > pq_memo_key;
    // Receiver's KEM encapsulation to initiator's key (base64)
    fc::optional< std::string > kem_ct_to_initiator;""",
    """    // BTS-PQ-1 Task 3.2: P2P bidirectional KEM handshake
    // Responder's PQ memo key (ML-KEM-1024 encapsulation key, base58)
    fc::optional< std::string > pq_memo_key;
    // Responder's ML-DSA-87 identity key (base58), used to verify the transcript signature
    fc::optional< std::string > pq_identity_key;
    // Responder's KEM encapsulation to the initiator's key (base58)
    fc::optional< std::string > kem_ct_to_initiator;""",
    "hpp/connection_accepted fields",
)
hpp = replace_once(
    hpp,
    """  struct address_request_message
  {
    static const core_message_type_enum type;

    address_request_message() {}
  };""",
    """  struct address_request_message
  {
    static const core_message_type_enum type;

    // BTS-PQ-1 Task 3.2: initiator-to-responder ML-KEM-1024 ciphertext (base58).
    // Sent after connection_accepted so the responder can complete the
    // bidirectional KEM handshake.
    fc::optional< std::string > pq_kem_ct_to_responder;

    address_request_message() {}
  };""",
    "hpp/address_request field",
)
CORE_HPP.write_text(hpp)

# ---------------------------------------------------------------------------
# core_messages.cpp (FC_REFLECT must match field order exactly)
# ---------------------------------------------------------------------------
cpp = CORE_CPP.read_text()
cpp = replace_once(
    cpp,
    """                                     (node_public_key)
                                     (signed_signature)
                                     (chain_id)
                                     (user_data)
                                     (pq_transcript_signature) )""",
    """                                     (node_public_key)
                                     (signed_shared_secret)
                                     (chain_id)
                                     (user_data) )""",
    "cpp/hello reflect",
)
cpp = replace_once(
    cpp,
    """                                                   (pq_memo_key)
                                                   (kem_ct_to_initiator)
                                                   (pq_transcript_signature) )""",
    """                                                   (pq_memo_key)
                                                   (pq_identity_key)
                                                   (kem_ct_to_initiator)
                                                   (pq_transcript_signature) )""",
    "cpp/connection_accepted reflect",
)
cpp = replace_once(
    cpp,
    "FC_REFLECT_DERIVED_NO_TYPENAME( graphene::net::address_request_message, BOOST_PP_SEQ_NIL, BOOST_PP_SEQ_NIL )",
    "FC_REFLECT_DERIVED_NO_TYPENAME( graphene::net::address_request_message, BOOST_PP_SEQ_NIL,\n"
    "                                                   (pq_kem_ct_to_responder) )",
    "cpp/address_request reflect",
)
CORE_CPP.write_text(cpp)

# ---------------------------------------------------------------------------
# peer_connection.hpp: handshake intermediates
# ---------------------------------------------------------------------------
peer = PEER_HPP.read_text()
peer = replace_once(
    peer,
    """      std::array<unsigned char, 32> pq_session_secret;
      bool has_pq_session_secret = false;""",
    """      std::array<unsigned char, 32> pq_session_secret;
      bool has_pq_session_secret = false;
      /// Peer's ML-KEM-1024 encapsulation key (raw bytes)
      std::vector<char> pq_peer_encapsulation_key;
      /// Directional ML-KEM shared secrets for the bidirectional handshake
      std::vector<char> pq_ss_i2r;
      std::vector<char> pq_ss_r2i;
      /// Transcript hash (SHA-384) bound into the session key derivation
      fc::optional<fc::sha384> pq_transcript_hash;""",
    "peer/fields",
)
PEER_HPP.write_text(peer)

# ---------------------------------------------------------------------------
# node_impl.hxx: generate_hello_user_data stays argument-less
# ---------------------------------------------------------------------------
impl = NODE_IMPL.read_text()
impl = replace_once(
    impl,
    "      fc::variant_object generate_hello_user_data( const std::string& pq_transcript_signature );",
    "      fc::variant_object generate_hello_user_data();",
    "impl/generate_hello_user_data",
)
NODE_IMPL.write_text(impl)

# ---------------------------------------------------------------------------
# node.cpp
# ---------------------------------------------------------------------------
src = NODE.read_text()

helper = """

   // BTS-PQ-1 D12: canonical handshake transcript for P2P PQ downgrade protection.
   // Packs hello_message (upstream field order), user_data without the
   // pq_transcript_sig entry, then the connection_accepted fields that precede
   // the signature. Both peers must produce identical bytes.
   static fc::sha384 compute_p2p_pq_transcript(
      const hello_message& hello,
      const fc::optional<std::string>& pq_memo_key = fc::optional<std::string>(),
      const fc::optional<std::string>& kem_ct = fc::optional<std::string>(),
      const fc::optional<std::string>& pq_identity_key = fc::optional<std::string>() )
   {
      fc::sha384::encoder enc;
      fc::raw::pack( enc, hello.user_agent );
      fc::raw::pack( enc, hello.core_protocol_version );
      fc::raw::pack( enc, hello.inbound_address );
      fc::raw::pack( enc, hello.inbound_port );
      fc::raw::pack( enc, hello.outbound_port );
      fc::raw::pack( enc, hello.node_public_key );
      fc::raw::pack( enc, hello.signed_shared_secret );
      fc::raw::pack( enc, hello.chain_id );
      fc::mutable_variant_object user_data( hello.user_data );
      user_data.erase( "pq_transcript_sig" );
      fc::raw::pack( enc, fc::variant_object( user_data ) );
      fc::raw::pack( enc, pq_memo_key );
      fc::raw::pack( enc, pq_identity_key );
      fc::raw::pack( enc, kem_ct );
      return enc.result();
   }
"""
src = replace_once(
    src,
    "namespace graphene { namespace net { namespace detail {\n",
    "namespace graphene { namespace net { namespace detail {\n" + helper,
    "node/helper insert",
)

# 1. Classical signature validation on the hello message.
src = replace_between(
    src,
    "      // Validate the peer's public key.\n",
    "      // BTS-PQ-1 Task 3.2: P2P transcript-signed downgrade protection\n      // Verify the peer's ML-DSA-87 transcript signature if present.",
    """      // Validate the peer's public key. The hello message signs the classical
      // ECDH shared secret with a compact secp256k1 signature (upstream layout).
      fc::optional<fc::ecc::public_key> expected_node_public_key;
      try
      {
         fc::sha256::encoder shared_secret_encoder;
         fc::sha512 shared_secret = originating_peer->get_shared_secret();
         shared_secret_encoder.write(shared_secret.data(), sizeof(shared_secret));
         expected_node_public_key = fc::ecc::public_key(
            hello_message_received.signed_shared_secret, shared_secret_encoder.result(), false );
      }
      catch( const fc::exception& e )
      {
         wlog( "Error when validating signature in hello message from peer ${peer}: ${e}",
               ("peer", remote_endpoint)("e", e.to_detail_string()) );
      }

      if( !expected_node_public_key
          || hello_message_received.node_public_key != expected_node_public_key->serialize() )
      {
         wlog( "Invalid signature in hello message from peer ${peer}",
               ("peer", remote_endpoint) );
         connection_rejected_message connection_rejected( _user_agent_string, core_protocol_version,
                                                          *remote_endpoint,
                                                          rejection_reason_code::invalid_hello_message,
                                                          "Invalid signature in hello message" );
         originating_peer->their_state = peer_connection::their_connection_state::connection_rejected;
         originating_peer->send_message( message(connection_rejected) );
         disconnect_from_peer( originating_peer, connection_rejected.reason_string );
         return;
      }

""",
    "node/signature validation",
)

# 2. PQ transcript signature verification + pq_required / pq_format gates.
src = replace_between(
    src,
    "      // BTS-PQ-1 Task 3.2: P2P transcript-signed downgrade protection\n      // Verify the peer's ML-DSA-87 transcript signature if present.",
    "      // this already_connected check must come before we fill in peer data below",
    """      // BTS-PQ-1 D12/Task 3.2: P2P transcript-signed downgrade protection.
      // The ML-DSA-87 transcript signature travels in user_data["pq_transcript_sig"],
      // so hello_message keeps the upstream reflected field order.
      const bool peer_sent_pq_sig = hello_message_received.user_data.contains( "pq_transcript_sig" );
      if( _node_configuration.pq_required && !peer_sent_pq_sig )
      {
         wlog( "PQ required but peer ${peer} sent no PQ transcript signature", ("peer", remote_endpoint) );
         connection_rejected_message connection_rejected( _user_agent_string, core_protocol_version,
                                                          *remote_endpoint,
                                                          rejection_reason_code::unspecified,
                                                          "pq_required_but_peer_is_legacy" );
         originating_peer->their_state = peer_connection::their_connection_state::connection_rejected;
         originating_peer->send_message( message(connection_rejected) );
         disconnect_from_peer( originating_peer, "PQ required but peer is legacy" );
         return;
      }
      if( _node_configuration.pq_required )
      {
         const std::string our_format =
            _delegate->get_block_time( _delegate->get_head_block_id() ) >= fc::time_point_sec(1893456000)
               ? "current" : "legacy";
         const std::string peer_format = hello_message_received.user_data.contains( "pq_format" )
               ? hello_message_received.user_data["pq_format"].as_string() : "legacy";
         if( peer_format != our_format )
         {
            wlog( "PQ format mismatch with peer ${peer}: ours ${ours}, theirs ${theirs}",
                  ("peer", remote_endpoint)("ours", our_format)("theirs", peer_format) );
            connection_rejected_message connection_rejected( _user_agent_string, core_protocol_version,
                                                             *remote_endpoint,
                                                             rejection_reason_code::unspecified,
                                                             "pq_format_mismatch" );
            originating_peer->their_state = peer_connection::their_connection_state::connection_rejected;
            originating_peer->send_message( message(connection_rejected) );
            disconnect_from_peer( originating_peer, "PQ format mismatch" );
            return;
         }
      }
      if( peer_sent_pq_sig )
      {
         if( !hello_message_received.user_data.contains( "pq_identity_key" ) )
         {
            wlog( "Peer ${peer} sent a PQ transcript signature but no pq_identity_key",
                  ("peer", remote_endpoint) );
            if( _node_configuration.pq_required )
            {
               disconnect_from_peer( originating_peer, "Missing PQ identity key in hello" );
               return;
            }
         }
         else
         {
            try
            {
               fc::mldsa87_public_key peer_pq_pub_key = fc::mldsa87_public_key::from_base58(
                  hello_message_received.user_data["pq_identity_key"].as_string() );
               fc::sha384 transcript_hash = compute_p2p_pq_transcript( hello_message_received );
               std::vector<char> pq_sig_bytes = fc::from_base58(
                  hello_message_received.user_data["pq_transcript_sig"].as_string() );
               fc::verify_result result = fc::pq_dual_verify(
                  peer_pq_pub_key,
                  std::vector<char>( transcript_hash.data(), transcript_hash.data() + 48 ),
                  pq_sig_bytes );
               if( !result.verified() )
               {
                  wlog( "Invalid PQ transcript signature in hello message from peer ${peer}",
                        ("peer", remote_endpoint) );
                  if( _node_configuration.pq_required )
                  {
                     disconnect_from_peer( originating_peer, "Invalid PQ transcript signature" );
                     return;
                  }
               }
               else
               {
                  ilog( "Verified PQ transcript signature from peer ${peer}", ("peer", remote_endpoint) );
               }
            }
            catch( const fc::exception& e )
            {
               wlog( "Failed to verify PQ transcript signature from peer ${peer}: ${e}",
                     ("peer", remote_endpoint)("e", e.to_detail_string()) );
               if( _node_configuration.pq_required )
               {
                  disconnect_from_peer( originating_peer, "PQ transcript verification failed" );
                  return;
               }
            }
         }
      }

""",
    "node/pq transcript verify",
)

# 3. Parse and store the initiator's encapsulation key.
src = replace_between(
    src,
    "      // BTS-PQ-1 Task 3.2: P2P PQ KEM handshake\n      // If pq_required is set, peer must provide PQ memo key",
    "      // if they didn't provide a last known fork, try to guess it",
    """      // BTS-PQ-1 Task 3.2: parse the initiator's ML-KEM-1024 encapsulation key.
      if( hello_message_received.user_data.contains( "pq_memo_key" ) )
      {
         try
         {
            fc::mlkem_encapsulation_key peer_ek = fc::mlkem_encapsulation_key::from_base58(
               hello_message_received.user_data["pq_memo_key"].as_string() );
            originating_peer->pq_peer_encapsulation_key = peer_ek.data();
         }
         catch( const fc::exception& e )
         {
            wlog( "Invalid PQ memo key from peer ${peer}: ${e}",
                  ("peer", remote_endpoint)("e", e.to_detail_string()) );
            originating_peer->pq_peer_encapsulation_key.clear();
            if( _node_configuration.pq_required )
            {
               disconnect_from_peer( originating_peer, "pq_handshake_failed" );
               return;
            }
         }
      }

""",
    "node/pq memo key parse",
)

# 4. Responder side of the handshake: build and sign connection_accepted.
src = replace_between(
    src,
    "            // BTS-PQ-1 Task 3.2: P2P bidirectional KEM handshake\n            // Send connection_accepted with our PQ memo key",
    "            originating_peer->send_message(message(conn_accepted));",
    """            // BTS-PQ-1 Task 3.2: build connection_accepted with our PQ identity
            // and encapsulation key, plus an ML-KEM ciphertext to the initiator.
            connection_accepted_message conn_accepted;
            if( _node_configuration.pq_encapsulation_key.valid() )
               conn_accepted.pq_memo_key = _node_configuration.pq_encapsulation_key->to_base58();
            if( _node_configuration.pq_signing_key.valid() )
            {
               fc::mldsa87_public_key identity_pub = _node_configuration.pq_signing_key->public_key();
               conn_accepted.pq_identity_key = fc::to_base58(
                  std::vector<char>( identity_pub.data().begin(), identity_pub.data().end() ) );
            }

            if( !originating_peer->pq_peer_encapsulation_key.empty() )
            {
               try
               {
                  fc::mlkem_encapsulation_key peer_ek( originating_peer->pq_peer_encapsulation_key );
                  auto encaps = fc::mlkem1024_encaps( peer_ek );
                  conn_accepted.kem_ct_to_initiator = fc::to_base58( encaps.ciphertext );
                  originating_peer->pq_ss_r2i.assign(
                     encaps.shared_secret.begin(), encaps.shared_secret.end() );
               }
               catch( const fc::exception& e )
               {
                  wlog( "Failed to encapsulate to peer's PQ key: ${e}", ("e", e.to_detail_string()) );
                  if( _node_configuration.pq_required )
                  {
                     disconnect_from_peer( originating_peer, "pq_handshake_failed" );
                     return;
                  }
               }
            }

            // Bind hello || connection_accepted into the transcript hash.
            fc::sha384 transcript_hash = compute_p2p_pq_transcript(
               hello_message_received,
               conn_accepted.pq_memo_key,
               conn_accepted.kem_ct_to_initiator,
               conn_accepted.pq_identity_key );
            originating_peer->pq_transcript_hash = transcript_hash;

            if( _node_configuration.pq_signing_key.valid() )
            {
               auto pq_sig = _node_configuration.pq_signing_key->sign(
                  std::vector<char>( transcript_hash.data(), transcript_hash.data() + 48 ) );
               conn_accepted.pq_transcript_signature = fc::to_base58( pq_sig );
            }

""",
    "node/conn_accepted build",
)

# 5. Initiator side: verify responder signature and finish the KEM.
src = replace_between(
    src,
    "      // BTS-PQ-1 Task 3.2: P2P transcript-signed downgrade protection\n      // Verify the responder's ML-DSA-87 transcript signature if present.",
    '      ilog( "Received a connection_accepted in response to my \\"hello\\" from ${peer}",',
    """      // BTS-PQ-1 Task 3.2: verify the responder's ML-DSA-87 transcript signature.
      if( conn_accepted.pq_transcript_signature.valid() && originating_peer->last_hello_message.valid() )
      {
         if( !conn_accepted.pq_identity_key.valid() )
         {
            wlog( "Peer ${peer} sent a PQ transcript signature but no pq_identity_key",
                  ("peer", originating_peer->get_remote_endpoint()) );
            if( _node_configuration.pq_required )
            {
               disconnect_from_peer( originating_peer, "Missing PQ identity key in connection_accepted" );
               return;
            }
         }
         else
         {
            try
            {
               fc::mldsa87_public_key responder_pq_pub_key = fc::mldsa87_public_key::from_base58(
                  *conn_accepted.pq_identity_key );
               fc::sha384 transcript_hash = compute_p2p_pq_transcript(
                  *originating_peer->last_hello_message,
                  conn_accepted.pq_memo_key,
                  conn_accepted.kem_ct_to_initiator,
                  conn_accepted.pq_identity_key );
               originating_peer->pq_transcript_hash = transcript_hash;
               std::vector<char> pq_sig_bytes = fc::from_base58( *conn_accepted.pq_transcript_signature );
               fc::verify_result result = fc::pq_dual_verify(
                  responder_pq_pub_key,
                  std::vector<char>( transcript_hash.data(), transcript_hash.data() + 48 ),
                  pq_sig_bytes );
               if( !result.verified() )
               {
                  wlog( "Invalid PQ transcript signature in connection_accepted from peer ${peer}",
                        ("peer", originating_peer->get_remote_endpoint()) );
                  if( _node_configuration.pq_required )
                  {
                     disconnect_from_peer( originating_peer,
                                           "Invalid PQ transcript signature in connection_accepted" );
                     return;
                  }
               }
               else
               {
                  ilog( "Verified PQ transcript signature in connection_accepted from peer ${peer}",
                        ("peer", originating_peer->get_remote_endpoint()) );
               }
            }
            catch( const fc::exception& e )
            {
               wlog( "Failed to verify PQ transcript signature from peer ${peer}: ${e}",
                     ("peer", originating_peer->get_remote_endpoint())("e", e.to_detail_string()) );
               if( _node_configuration.pq_required )
               {
                  disconnect_from_peer( originating_peer, "PQ transcript verification failed" );
                  return;
               }
            }
         }
      }

      // BTS-PQ-1 Task 3.2: complete the bidirectional KEM as the initiator.
      fc::optional<std::string> kem_ct_to_responder;
      if( conn_accepted.pq_memo_key.valid() && conn_accepted.kem_ct_to_initiator.valid()
          && _node_configuration.pq_encapsulation_key.valid()
          && originating_peer->last_hello_message.valid() )
      {
         try
         {
            FC_ASSERT( _node_configuration.pq_decapsulation_key.valid(),
                       "PQ decapsulation key not configured for this node" );
            fc::mlkem_encapsulation_key responder_ek =
               fc::mlkem_encapsulation_key::from_base58( *conn_accepted.pq_memo_key );
            std::vector<char> r2i_ct = fc::from_base58( *conn_accepted.kem_ct_to_initiator );
            std::array<unsigned char, 32> ss_r2i_arr =
               fc::mlkem1024_decaps( *_node_configuration.pq_decapsulation_key, r2i_ct );
            originating_peer->pq_ss_r2i.assign( ss_r2i_arr.begin(), ss_r2i_arr.end() );
            originating_peer->pq_peer_encapsulation_key = responder_ek.data();

            auto encaps = fc::mlkem1024_encaps( responder_ek );
            originating_peer->pq_ss_i2r.assign(
               encaps.shared_secret.begin(), encaps.shared_secret.end() );
            kem_ct_to_responder = fc::to_base58( encaps.ciphertext );

            fc::sha384 transcript_hash = originating_peer->pq_transcript_hash.valid()
               ? *originating_peer->pq_transcript_hash
               : compute_p2p_pq_transcript( *originating_peer->last_hello_message,
                                            conn_accepted.pq_memo_key,
                                            conn_accepted.kem_ct_to_initiator,
                                            conn_accepted.pq_identity_key );
            fc::sha512 classical_secret = originating_peer->get_shared_secret();
            std::vector<char> classical_vec( classical_secret.data(), classical_secret.data() + 32 );
            std::vector<char> transcript_vec( transcript_hash.data(), transcript_hash.data() + 48 );
            std::vector<char> session_key = fc::derive_p2p_session_key(
               classical_vec,
               originating_peer->pq_ss_i2r,
               originating_peer->pq_ss_r2i,
               _node_configuration.pq_encapsulation_key->data(),
               responder_ek.data(),
               transcript_vec );
            std::copy( session_key.begin(), session_key.end(),
                       originating_peer->pq_session_secret.begin() );
            originating_peer->has_pq_session_secret = true;
            ilog( "PQ bidirectional KEM handshake completed with peer ${peer}",
                  ("peer", originating_peer->get_remote_endpoint()) );
         }
         catch( const fc::exception& e )
         {
            wlog( "PQ KEM handshake failed with peer ${peer}: ${e}",
                  ("peer", originating_peer->get_remote_endpoint())("e", e.to_detail_string()) );
            if( _node_configuration.pq_required )
            {
               disconnect_from_peer( originating_peer, "pq_handshake_failed" );
               return;
            }
         }
      }

""",
    "node/conn_accepted verify+kem",
)

# 6. Send the responder's ciphertext with the address request.
src = replace_once(
    src,
    """      originating_peer->expecting_address_message = true;
      originating_peer->send_message(address_request_message());
   }

    void node_impl::on_connection_rejected_message""",
    """      originating_peer->expecting_address_message = true;
      address_request_message addr_request;
      addr_request.pq_kem_ct_to_responder = kem_ct_to_responder;
      originating_peer->send_message(addr_request);
   }

    void node_impl::on_connection_rejected_message""",
    "node/address_request send",
)

# 7. Responder decapsulates the initiator's ciphertext.
src = replace_once(
    src,
    "    void node_impl::on_address_request_message(peer_connection* originating_peer, const address_request_message&)\n",
    "    void node_impl::on_address_request_message(peer_connection* originating_peer, const address_request_message& request)\n",
    "node/address_request signature",
)
src = replace_once(
    src,
    """      dlog( "Received an address request message from peer ${peer}",
            ("peer", originating_peer->get_remote_endpoint()) );

      address_message reply;""",
    """      dlog( "Received an address request message from peer ${peer}",
            ("peer", originating_peer->get_remote_endpoint()) );

      // BTS-PQ-1 Task 3.2: responder completes the bidirectional KEM by
      // decapsulating the initiator's ciphertext.
      if( request.pq_kem_ct_to_responder.valid()
          && _node_configuration.pq_decapsulation_key.valid()
          && _node_configuration.pq_encapsulation_key.valid()
          && originating_peer->pq_transcript_hash.valid()
          && !originating_peer->pq_peer_encapsulation_key.empty() )
      {
         try
         {
            std::vector<char> i2r_ct = fc::from_base58( *request.pq_kem_ct_to_responder );
            std::array<unsigned char, 32> ss_i2r_arr =
               fc::mlkem1024_decaps( *_node_configuration.pq_decapsulation_key, i2r_ct );
            originating_peer->pq_ss_i2r.assign( ss_i2r_arr.begin(), ss_i2r_arr.end() );

            fc::sha512 classical_secret = originating_peer->get_shared_secret();
            std::vector<char> classical_vec( classical_secret.data(), classical_secret.data() + 32 );
            std::vector<char> transcript_vec( originating_peer->pq_transcript_hash->data(),
                                              originating_peer->pq_transcript_hash->data() + 48 );
            std::vector<char> session_key = fc::derive_p2p_session_key(
               classical_vec,
               originating_peer->pq_ss_i2r,
               originating_peer->pq_ss_r2i,
               originating_peer->pq_peer_encapsulation_key,
               _node_configuration.pq_encapsulation_key->data(),
               transcript_vec );
            std::copy( session_key.begin(), session_key.end(),
                       originating_peer->pq_session_secret.begin() );
            originating_peer->has_pq_session_secret = true;
            ilog( "PQ bidirectional KEM handshake completed with peer ${peer} (responder side)",
                  ("peer", originating_peer->get_remote_endpoint()) );
         }
         catch( const fc::exception& e )
         {
            wlog( "PQ KEM handshake failed with peer ${peer}: ${e}",
                  ("peer", originating_peer->get_remote_endpoint())("e", e.to_detail_string()) );
            if( _node_configuration.pq_required )
            {
               disconnect_from_peer( originating_peer, "pq_handshake_failed" );
               return;
            }
         }
      }

      address_message reply;""",
    "node/address_request decaps",
)

# 8. send_hello_message: sign the transcript, keep the signature in user_data.
src = replace_between(
    src,
    "      hello_message hello(_user_agent_string,",
    "      peer->send_message(message(hello));",
    """      fc::variant_object user_data = generate_hello_user_data();
      hello_message hello(_user_agent_string,
                          core_protocol_version,
                          inbound_address,
                          inbound_port,
                          outbound_port,
                          _node_public_key,
                          signature,
                          _chain_id,
                          user_data);

      // BTS-PQ-1 Task 3.2: sign the hello transcript with ML-DSA-87 and carry
      // the signature in user_data so the reflected field order stays upstream.
      if( _node_configuration.pq_signing_key.valid() )
      {
         fc::sha384 transcript_hash = compute_p2p_pq_transcript( hello );
         auto pq_sig = _node_configuration.pq_signing_key->sign(
            std::vector<char>( transcript_hash.data(), transcript_hash.data() + 48 ) );
         fc::mutable_variant_object ud( user_data );
         ud["pq_transcript_sig"] = fc::to_base58( pq_sig );
         hello.user_data = ud;
      }

""",
    "node/send_hello_message",
)

NODE.write_text(src)
print("P2P hello/handshake repair applied.")
