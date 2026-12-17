#!/usr/bin/env python3
import sys

with open('libraries/protocol/include/graphene/protocol/pq_key.hpp', 'r') as f:
    content = f.read()

# The file has 'namespace fc { namespace raw {' at line 18 but missing closing braces
# Add the pq_kem_key_type serialization code and fix closing braces

old_end = '}} // namespace fc::raw\n'

new_end = '''}} // namespace fc::raw
} // namespace fc

// pack/unpack/pack_size for pq_kem_key_type (exact-size, no length prefix)
// Tag 0 = ML-KEM-1024 encapsulation key (1568 bytes)
namespace fc { namespace raw {
   template<typename Stream>
   inline void pack( Stream& s, const graphene::protocol::pq_kem_key_type& v, uint32_t _max_depth = FC_PACK_MAX_DEPTH )
   {
      FC_ASSERT( _max_depth > 0 );
      FC_ASSERT( v.data().size() == fc::ML_KEM_1024_ENCAP_KEY_SIZE,
                 "pq_kem_key_type: ML-KEM-1024 EK must be 1568 bytes" );
      uint8_t tag = v.which(); // always 0 for ML-KEM-1024
      s.write( (const char*)&tag, 1 );
      s.write( v.data().data(), v.data().size() );
   }

   template<typename Stream>
   inline void unpack( Stream& s, graphene::protocol::pq_kem_key_type& v, uint32_t _max_depth = FC_PACK_MAX_DEPTH )
   {
      FC_ASSERT( _max_depth > 0 );
      uint8_t tag = 0;
      s.read( (char*)&tag, 1 );
      FC_ASSERT( tag == 0, "pq_kem_key_type: only tag 0 (ML-KEM-1024 EK) is supported" );
      constexpr size_t DATA_SIZE = fc::ML_KEM_1024_ENCAP_KEY_SIZE; // 1568
      FC_ASSERT( s.remaining() >= DATA_SIZE, "insufficient bytes for pq_kem_key_type" );
      std::vector<char> data( DATA_SIZE );
      s.read( data.data(), DATA_SIZE );
      v = graphene::protocol::pq_kem_key_type( data );
   }

   // The generic fc::raw pack template dispatches reflected types through
   // detail::if_reflected -> detail::if_enum. Route nested pack/unpack back to
   // the exact-size codec above so a pq_kem_key_type inside a map, pair or
   // static_variant serializes identically to a top-level key.
   namespace detail {
      template<>
      struct if_enum<graphene::protocol::pq_kem_key_type, void>
      {
         template<typename Stream>
         static void pack( Stream& s, const graphene::protocol::pq_kem_key_type& v, uint32_t _max_depth )
         {
            fc::raw::pack( s, v, _max_depth );
         }
         template<typename Stream>
         static void unpack( Stream& s, graphene::protocol::pq_kem_key_type& v, uint32_t _max_depth )
         {
            fc::raw::unpack( s, v, _max_depth );
         }
      };
   }

   inline size_t pack_size( const graphene::protocol::pq_kem_key_type& v )
   {
      return 1 + v.data().size();
   }
}} // namespace fc::raw
} // namespace fc'''

if content.endswith('}} // namespace fc::raw\n'):
    content = content.replace('}} // namespace fc::raw\n', '''}} // namespace fc::raw
} // namespace fc

// pack/unpack/pack_size for pq_kem_key_type (exact-size, no length prefix)
// Tag 0 = ML-KEM-1024 encapsulation key (1568 bytes)
namespace fc { namespace raw {
   template<typename Stream>
   inline void pack( Stream& s, const graphene::protocol::pq_kem_key_type& v, uint32_t _max_depth = FC_PACK_MAX_DEPTH )
   {
      FC_ASSERT( _max_depth > 0 );
      FC_ASSERT( v.data().size() == fc::ML_KEM_1024_ENCAP_KEY_SIZE,
                 "pq_kem_key_type: ML-KEM-1024 EK must be 1568 bytes" );
      uint8_t tag = v.which(); // always 0 for ML-KEM-1024
      s.write( (const char*)&tag, 1 );
      s.write( v.data().data(), v.data().size() );
   }

   template<typename Stream>
   inline void unpack( Stream& s, graphene::protocol::pq_kem_key_type& v, uint32_t _max_depth = FC_PACK_MAX_DEPTH )
   {
      FC_ASSERT( _max_depth > 0 );
      uint8_t tag = 0;
      s.read( (char*)&tag, 1 );
      FC_ASSERT( tag == 0, "pq_kem_key_type: only tag 0 (ML-KEM-1024 EK) is supported" );
      constexpr size_t DATA_SIZE = fc::ML_KEM_1024_ENCAP_KEY_SIZE; // 1568
      FC_ASSERT( s.remaining() >= DATA_SIZE, "insufficient bytes for pq_kem_key_type" );
      std::vector<char> data( DATA_SIZE );
      s.read( data.data(), DATA_SIZE );
      v = graphene::protocol::pq_kem_key_type( data );
   }

   // The generic fc::raw pack template dispatches reflected types through
   // detail::if_reflected -> detail::if_enum. Route nested pack/unpack back to
   // the exact-size codec above so a pq_kem_key_type inside a map, pair or
   // static_variant serializes identically to a top-level key.
   namespace detail {
      template<>
      struct if_enum<graphene::protocol::pq_kem_key_type, void>
      {
         template<typename Stream>
         static void pack( Stream& s, const graphene::protocol::pq_kem_key_type& v, uint32_t _max_depth )
         {
            fc::raw::pack( s, v, _max_depth );
         }
         template<typename Stream>
         static void unpack( Stream& s, graphene::protocol::pq_kem_key_type& v, uint32_t _max_depth )
         {
            fc::raw::unpack( s, v, _max_depth );
         }
      };
   }

   inline size_t pack_size( const graphene::protocol::pq_kem_key_type& v )
   {
      return 1 + v.data().size();
   }
}} // namespace fc::raw
} // namespace fc''', 1)
    with open('libraries/protocol/include/graphene/protocol/pq_key.hpp', 'w') as f:
        f.write(content)
    print('Success')
else:
    print('Not found - checking content ending')
    print(repr(content[-100:]))