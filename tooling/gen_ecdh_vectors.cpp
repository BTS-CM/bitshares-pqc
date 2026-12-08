// BTS-PQ-1 Task 0.2: ECDH vector generator (standalone OpenSSL version)
// Generates 8 fixed key pairs and their shared secrets using OpenSSL directly.
// The results are identical to fc's ECDH implementation:
//   private_key = regenerate(SHA-256(seed))
//   shared_secret = SHA-512( x-coordinate of (public_key * private_key) )
// These vectors pin the legacy ECDH output so the constant-time replacement
// can be verified to produce byte-identical results.

#include <openssl/ec.h>
#include <openssl/obj_mac.h>
#include <openssl/sha.h>
#include <openssl/bn.h>
#include <iostream>
#include <iomanip>
#include <string>
#include <cstring>

static std::string hex_of( const unsigned char* data, size_t len ) {
   static const char* hex = "0123456789abcdef";
   std::string result;
   result.reserve( len * 2 );
   for (size_t i = 0; i < len; ++i) {
      result += hex[(data[i] >> 4) & 0xF];
      result += hex[data[i] & 0xF];
   }
   return result;
}

// fc uses SHA-256 of the seed string to derive the private key scalar
static void sha256_hash( const std::string& input, unsigned char out[32] ) {
   SHA256_CTX ctx;
   SHA256_Init( &ctx );
   SHA256_Update( &ctx, input.data(), input.size() );
   SHA256_Final( out, &ctx );
}

// fc uses SHA-512 of the x-coordinate (public_key data + 1, size - 1)
static void sha512_hash( const unsigned char* data, size_t len, unsigned char out[64] ) {
   SHA512_CTX ctx;
   SHA512_Init( &ctx );
   SHA512_Update( &ctx, data, len );
   SHA512_Final( out, &ctx );
}

int main()
{
   const char* seeds[8] = {
      "BTS-PQ-1-ECDH-vector-00",
      "BTS-PQ-1-ECDH-vector-01",
      "BTS-PQ-1-ECDH-vector-02",
      "BTS-PQ-1-ECDH-vector-03",
      "BTS-PQ-1-ECDH-vector-04",
      "BTS-PQ-1-ECDH-vector-05",
      "BTS-PQ-1-ECDH-vector-06",
      "BTS-PQ-1-ECDH-vector-07"
   };

   EC_GROUP* group = EC_GROUP_new_by_curve_name( NID_secp256k1 );
   const EC_POINT* generator = EC_GROUP_get0_generator( group );
   BIGNUM* order = BN_new();
   EC_GROUP_get_order( group, order, nullptr );

   BN_CTX* bn_ctx = BN_CTX_new();

   // Derive 8 private keys from seeds
   BIGNUM* priv_bns[8];
   EC_POINT* pub_points[8];
   unsigned char pub_serialized[8][33];
   unsigned char seed_hashes[8][32];

   for (int i = 0; i < 8; ++i) {
      sha256_hash( seeds[i], seed_hashes[i] );

      // Convert seed hash to BIGNUM, reduce mod order
      BIGNUM* seed_bn = BN_bin2bn( seed_hashes[i], 32, nullptr );
      BN_mod( seed_bn, seed_bn, order, bn_ctx );
      priv_bns[i] = seed_bn;

      // Compute public key = priv * generator
      pub_points[i] = EC_POINT_new( group );
      EC_POINT_mul( group, pub_points[i], priv_bns[i], nullptr, nullptr, bn_ctx );

      // Serialize public key in compressed format (33 bytes, fc format)
      size_t pub_len = 33;
      EC_POINT_point2oct( group, pub_points[i], POINT_CONVERSION_COMPRESSED,
                          pub_serialized[i], pub_len, bn_ctx );
   }

   std::cout << "const char* ECDH_CT_VECTORS[][3] = {" << std::endl;
   for (int i = 0; i < 8; ++i) {
      // Compute shared secret = priv_i * pub_i (same index, matching test)
      EC_POINT* shared = EC_POINT_new( group );
      EC_POINT_mul( group, shared, nullptr, pub_points[i], priv_bns[i], bn_ctx );

      // Serialize shared point (compressed)
      unsigned char shared_serialized[33];
      size_t shared_len = 33;
      EC_POINT_point2oct( group, shared, POINT_CONVERSION_COMPRESSED,
                          shared_serialized, shared_len, bn_ctx );

      // fc hashes SHA-512 over (serialized + 1, size - 1) = x-coordinate only (32 bytes)
      unsigned char secret[64];
      sha512_hash( shared_serialized + 1, 32, secret );

      std::cout << "   { \"" << hex_of( seed_hashes[i], 32 ) << "\", "
                << "\"" << hex_of( pub_serialized[i], 33 ) << "\", "
                << "\"" << hex_of( secret, 64 ) << "\" }";
      if (i < 7) std::cout << ",";
      std::cout << std::endl;

      EC_POINT_free( shared );
   }
   std::cout << "};" << std::endl;

   for (int i = 0; i < 8; ++i) {
      BN_free( priv_bns[i] );
      EC_POINT_free( pub_points[i] );
   }
   BN_free( order );
   BN_CTX_free( bn_ctx );
   EC_GROUP_free( group );

   return 0;
}
