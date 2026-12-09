# WP-C1 Implementation Plan — fc PQ Crypto Module

**Repo:** bitshares-core / libraries/fc
**Branch:** core/pq1-fc-crypto (one repo, no mix)
**Work package:** WP-C1 core/pq1-fc-crypto [P0-Blocking, weeks 2-3]
**Acceptance gate:** AX-1 — all ACVP KATs pass on openssl/aws-lc/liboqs backends; dudect constant-time spot checks; interop fixtures exported for x/interop-matrix.
**Frontier note:** ML-DSA signing, ML-KEM, and SLH-DSA are tagged `frontier|bow-out` in FIXME.md (ses-20261206-221006/007/008). This plan calls native backends (AWS-LC / OpenSSL 3.5 / liboqs) for the lattice primitives; fc supplies only the wrapper, value types, and combiner. No hand-rolled lattice math.

## 1. File structure

### Headers (include/fc/crypto/)

| File | Purpose |
|------|---------|
| `mldsa.hpp` | ML-DSA-87 keygen/sign/verify with hedged signing |
| `mlkem.hpp` | ML-KEM-1024 keygen/encaps/decaps |
| `slhdsa.hpp` | SLH-DSA-128s / 256s; agility registry entry only, no account-key use |
| `hybrid.hpp` | SP 800-56C HKDF-SHA-384 combiner over concatenated shared secrets |
| `aes_gcm.hpp` | AES-256-GCM AEAD wrapper deprecating CBC+checksum helpers |
| `argon2id.hpp` | Argon2id password KDF wrapper |
| `pq_types.hpp` | Value types: mldsa87_public_key, mldsa_signature, slhdsa_* keys, hybrid_signature, mlkem_encaps_key, mlkem_ciphertext; FC_REFLECT, JSON, base58 |

### Sources (src/crypto/)

`mldsa.cpp`, `mlkem.cpp`, `slhdsa.cpp`, `hybrid.cpp`, `aes_gcm.cpp`, `argon2id.cpp`, `pq_types.cpp`.

### Function signatures

**mldsa.hpp**
```cpp
namespace fc {

// Key material sizes (FIPS 204 Table 3 for ML-DSA-87)
constexpr size_t ML_DSA_87_PUBLIC_KEY_SIZE  = 2592;
constexpr size_t ML_DSA_87_SECRET_KEY_SIZE  = 4896;
constexpr size_t ML_DSA_87_SIGNATURE_SIZE   = 4627;
constexpr size_t ML_DSA_87_SEED_SIZE        = 32;

class mldsa87_public_key {
   public:
      mldsa87_public_key();
      explicit mldsa87_public_key(const std::vector<char>& data); // 2592 bytes
      const std::vector<char>& data() const;
      bool operator==(const mldsa87_public_key&) const;
      std::string to_base58() const;          // BTSMLD prefix, SHA-384 trunc checksum
      static mldsa87_public_key from_base58(const std::string&);
   private:
      struct impl;
      fc::fwd<impl, 64> my;
};

class mldsa87_private_key {
   public:
      mldsa87_private_key();
      static mldsa87_private_key generate();                   // hedged keygen from OS entropy
      static mldsa87_private_key from_seed(const std::array<unsigned char,32>& seed); // deterministic (FIPS 204)
      const std::vector<char>& data() const;                   // 4896 bytes
      mldsa87_public_key public_key() const;
      std::vector<char> sign(const std::vector<char>& message) const; // hedged signing
      bool verify(const mldsa87_public_key&, const std::vector<char>& message,
                  const std::vector<char>& signature) const; // static
   private:
      struct impl;
      fc::fwd<impl, 64> my;
};

// Hedged signing per FIPS 204: randomness = hash(secret || message || nonce_entropy)
std::vector<char> mldsa87_sign_hedged(const mldsa87_private_key&, const std::vector<char>& message,
                                      const std::vector<char>& extra_entropy);
bool mldsa87_verify(const mldsa87_public_key&, const std::vector<char>& message,
                    const std::vector<char>& signature);

} // namespace fc
FC_REFLECT(fc::mldsa87_public_key,  (data))
FC_REFLECT(fc::mldsa87_private_key, (data))
```

**mlkem.hpp**
```cpp
namespace fc {

constexpr size_t ML_KEM_1024_ENCAP_KEY_SIZE  = 1568;
constexpr size_t ML_KEM_1024_DECAP_KEY_SIZE  = 3168;
constexpr size_t ML_KEM_1024_CIPHERTEXT_SIZE = 1792;
constexpr size_t ML_KEM_1024_SEED_SIZE       = 64;
constexpr size_t ML_KEM_1024_SHARED_SECRET_SIZE = 32;

class mlkem_encapsulation_key {
   public:
      mlkem_encapsulation_key();
      explicit mlkem_encapsulation_key(const std::vector<char>& data); // 1568 bytes
      const std::vector<char>& data() const;
      std::string to_base58() const;          // BTSKEM prefix
      static mlkem_encapsulation_key from_base58(const std::string&);
   private:
      struct impl;
      fc::fwd<impl, 64> my;
};

class mlkem_decapsulation_key {
   public:
      mlkem_decapsulation_key();
      static mlkem_decapsulation_key generate();                  // from OS entropy
      static mlkem_decapsulation_key from_seed(const std::array<unsigned char,64>& seed); // deterministic
      const std::vector<char>& data() const;                      // 3168 bytes
      mlkem_encapsulation_key public_key() const;
   private:
      struct impl;
      fc::fwd<impl, 64> my;
};

class mlkem_ciphertext {
   public:
      mlkem_ciphertext();
      explicit mlkem_ciphertext(const std::vector<char>& data); // 1792 bytes
      const std::vector<char>& data() const;
   private:
      struct impl;
      fc::fwd<impl, 32> my;
};

// Key generation
std::pair<mlkem_encapsulation_key, mlkem_decapsulation_key> mlkem1024_keypair();
std::pair<mlkem_encapsulation_key, mlkem_decapsulation_key> mlkem1024_keypair_from_seed(const std::array<unsigned char,64>& seed);

// Encapsulation: returns ciphertext + shared secret
struct mlkem_encaps_result { mlkem_ciphertext ct; std::array<unsigned char,32> shared_secret; };
mlkem_encaps_result mlkem1024_encaps(const mlkem_encapsulation_key& ek);

// Decapsulation: returns shared secret
std::array<unsigned char,32> mlkem1024_decaps(const mlkem_decapsulation_key& dk, const mlkem_ciphertext& ct);

} // namespace fc
FC_REFLECT(fc::mlkem_encapsulation_key,  (data))
FC_REFLECT(fc::mlkem_decapsulation_key,  (data))
FC_REFLECT(fc::mlkem_ciphertext,         (data))
```

**slhdsa.hpp** (agility registry only)
```cpp
namespace fc {

enum class slhdsa_variant { slhdsa_128s, slhdsa_256s };

// Not for account keys. Stateful; release-signing use only under HSM-backed one-time state (WP-C7).
class slhdsa_public_key {
   public:
      explicit slhdsa_public_key(slhdsa_variant v, const std::vector<char>& data);
      const std::vector<char>& data() const;
      slhdsa_variant variant() const;
   private:
      struct impl;
      fc::fwd<impl, 32> my;
};

class slhdsa_private_key {
   public:
      explicit slhdsa_private_key(slhdsa_variant v, const std::vector<char>& data);
      const std::vector<char>& data() const;
      slhdsa_variant variant() const;
   private:
      struct impl;
      fc::fwd<impl, 64> my;
};

std::vector<char> slhdsa_sign(const slhdsa_private_key&, const std::vector<char>& message,
                              size_t& context_slot); // context_slot tracks state index
bool slhdsa_verify(const slhdsa_public_key&, const std::vector<char>& message,
                   const std::vector<char>& signature);

} // namespace fc
```

**hybrid.hpp** (SP 800-56C / SP 800-227 combiner)
```cpp
namespace fc {

// Concatenate classical shared secret (secp256k1 ECDH or X25519) with PQ shared secret (ML-KEM),
// derive final key material via HKDF-SHA-384 with context binding.
std::vector<char> hybrid_sp800_56c_combine(
   const std::vector<char>& classical_secret,   // may be empty for PQ-only
   const std::vector<char>& pq_secret,          // ML-KEM shared secret
   const std::vector<char>& context,            // domain separation string
   size_t output_len);                          // <= 48 bytes per HKDF-SHA-384

// One-shot memo key derivation: encapsulate ML-KEM to recipient EK, combine with ECDH,
std::vector<char> derive_memo_shared_secret(const mlkem_encapsulation_key& recipient_ek,
                                            const fc::ecc::public_key& classical_pub,
                                            const fc::ecc::private_key& classical_priv,
                                            const std::vector<char>& context);

} // namespace fc
```

**aes_gcm.hpp**
```cpp
namespace fc {

struct aes_gcm_sealed_box {
   std::vector<char> nonce;   // 12 bytes
   std::vector<char> ciphertext;
   std::vector<char> tag;     // 16 bytes
};

// Encrypts plaintext with AES-256-GCM (256-bit key, 96-bit nonce, 128-bit tag).
aes_gcm_sealed_box aes_256_gcm_seal(const std::array<unsigned char,32>& key,
                                    const std::vector<char>& plaintext,
                                    const std::vector<char>& aad = {});
std::vector<char> aes_256_gcm_open(const std::array<unsigned char,32>& key,
                                   const aes_gcm_sealed_box& box,
                                   const std::vector<char>& aad = {});

} // namespace fc
```

**argon2id.hpp**
```cpp
namespace fc {

// Password KDF per Section 3.4 (Argon2id). Output length configurable.
std::vector<char> argon2id_derive(const std::vector<char>& password,
                                  const std::vector<char>& salt,
                                  size_t output_len,
                                  uint32_t iterations = 3,
                                  uint32_t memory_kib = 65536,
                                  uint32_t parallelism = 4);

} // namespace fc
```

**pq_types.hpp**
```cpp
namespace fc {

// Hybrid signature: classical secp256k1 signature + ML-DSA-87 signature, both verified
// during transition (Section 3.1). 65 + 4627 = 4692 bytes.
class hybrid_signature {
   public:
      hybrid_signature();
      // data layout: [65-byte compact sig][4627-byte ML-DSA sig]
      explicit hybrid_signature(const std::vector<char>& data);
      const std::vector<char>& data() const;
      bool operator==(const hybrid_signature&) const;
   private:
      struct impl;
      fc::fwd<impl, 32> my;
};
constexpr size_t HYBRID_SIGNATURE_SIZE = 4692;

} // namespace fc
FC_REFLECT(fc::hybrid_signature, (data))

## 2. Backend abstraction — FC_PQ_IMPL switch

The `FC_PQ_IMPL` CMake switch (openssl \| aws-lc \| liboqs, default openssl) introduced in WP-C0 selects
the backend per primitive. Each backend maps as follows:

| Primitive | openssl (default) | aws-lc | liboqs |
|-----------|-------------------|--------|--------|
| ML-DSA-87 keygen/sign/verify | `EVP_MAC`/provider ML-DSA (OpenSSL 3.5 PQ provider) or stub + not-implemented error | AWS-LC `EVP_Q_digest`/`EVP_PKEY` ML-DSA-87 native | `OQS_KEM`/`OQS_SIG` ML-DSA-87 |
| ML-KEM-1024 encaps/decaps | OpenSSL 3.5 ML-KEM KEM via EVP | AWS-LC ML-KEM-1024 native | `OQS_KEM_mlkem_1024` |
| SLH-DSA-128s/256s | OpenSSL 3.5 SLH-DSA (registry only) | AWS-LC SLH-DSA | `OQS_SIG_sphincs*` |
| HKDF-SHA-384 (combiner) | `EVP_PKEY_derive`/`HKDF` | AWS-LC HKDF | OpenSSL fallback HKDF |
| AES-256-GCM | `EVP_aes_256_gcm()` | AWS-LC AES-GCM | OpenSSL fallback |
| Argon2id | libcrypt / libsodium Argon2id | libcrypt Argon2id | libcrypt Argon2id |

Implementation rules:
- fc headers declare the ABI; each `.cpp` contains `#if FC_PQ_IMPL == ...` blocks selecting the backend.
- Missing backend support (e.g. OpenSSL 3.5 without a PQ provider compiled in) throws `fc::pq_exception` with a clear message at runtime, never silent fallback to weak crypto.
- Hedged ML-DSA signing: entropy = SHA-384(secret_key || message || OS_random_nonce). The backend performs the lattice sign; fc supplies the hedged nonce construction.
- ML-DSA and ML-KEM are `frontier|bow-out` items; fc must not hand-roll lattice math. Use the backend native implementation and verify with ACVP KATs.
- Build matrix (from WP-C0): CI builds fc twice, once with `-DFC_PQ_IMPL=openssl`, once with `-DFC_PQ_IMPL=aws-lc`; liboqs behind the flag only.

CMake integration (add to libraries/fc/CMakeLists.txt):
```cmake
OPTION(FC_PQ_IMPL "PQ crypto backend: openssl, aws-lc, liboqs" openssl)
set(FC_PQ_SOURCES
   src/crypto/mldsa.cpp
   src/crypto/mlkem.cpp
   src/crypto/slhdsa.cpp
   src/crypto/hybrid.cpp
   src/crypto/aes_gcm.cpp
   src/crypto/argon2id.cpp
   src/crypto/pq_types.cpp
)
list(APPEND fc_sources ${FC_PQ_SOURCES})
# backend include dirs and link libs chosen per FC_PQ_IMPL value
```

## 3. Test plan

### 3.1 ACVP KAT vectors
NIST ACVP Key Affirmation Test vectors wire into `tests/crypto/pq_kat_test.cpp`:
- `ml_dsa_87_kat_test` — keygen, sign, verify vectors from NIST ACVP ML-DSA sample vectors (FIPS 204).
- `ml_kem_1024_kat_test` — keygen, encaps, decaps vectors (FIPS 203).
- `slh_dsa_128s_kat_test`, `slh_dsa_256s_kat_test` — verify-only vectors (registry only).
- `hybrid_kat_test` — HKDF-SHA-384 combiner known-answer vectors (SP 800-56C).
- `aes_gcm_kat_test` — AES-256-GCM encrypt/decrypt known answers.
- `argon2id_kat_test` — Argon2id test vectors from RFC 9106.

Each KAT test runs on all three backends (parameterized by `FC_PQ_IMPL`). Fail = commit blocks.

### 3.2 dudect constant-time checks
- `tests/crypto/dudect_mlkem_test.cpp` — encaps/decaps timing leakage on native (non-WASM) builds; collect ~1M traces, require p-value > 0.01 (no timing dependence on secret key bits).
- `tests/crypto/dudect_mldsa_sign_test.cpp` — signing timing vs. message; ML-DSA signing is `frontier` so this is a spot check only, pass/fail logged but does not gate AX-1 until a frontier reviewer signs off.
- Run under `dudect` harness compiled into the fc test binary.

### 3.3 Interop fixtures for x/interop-matrix
- Export golden fixtures from fc: brainkey-derived ML-DSA-87 key pairs, ML-KEM-1024 key pairs, hybrid signatures, sealed AES-GCM boxes.
- Write to `/workspace/build/fixtures/pqc/` as JSON + raw bytes, shared with bitshares-js and python-bitshares.
- WP-X3 interop-matrix CI job asserts byte-identical serialization across core (C++ reflector), JS serializer, and Python SDK for 100% of cases (AX-J1).
- Test vectors cover: legacy secp256k1, ML-DSA-87 variant tag 1, ML-DSA-65 tag 2, SLH-DSA tag 3, SHA-256 commitment tag 4; mixed authorities; account_migrate_pq operation.

### 3.4 Wycheproof-style edge vectors
- `tests/crypto/pq_edge_test.cpp` — combiner with empty classical secret (PQ-only), empty PQ secret (classical-only), zero-length context, max output length (48 bytes), truncated ciphertexts, malformed base58 prefixes, wrong prefix (BTSMLD vs BTSKEM), truncated checksum.

### 3.5 Test registration
Add to `tests/crypto/CMakeLists.txt` and `tests/CMakeLists.txt` (suite registration via `all_tests.cpp`):
```cpp
// tests/crypto/all_tests.cpp additions
#include <fc/crypto/mldsa.hpp>
BOOST_AUTO_TEST_SUITE(pq_crypto)
BOOST_AUTO_TEST_CASE(ml_dsa_87_kat_test)
BOOST_AUTO_TEST_CASE(ml_kem_1024_kat_test)
BOOST_AUTO_TEST_CASE(slhdsa_128s_kat_test)
BOOST_AUTO_TEST_CASE(slh_dsa_256s_kat_test)
BOOST_AUTO_TEST_CASE(hybrid_kat_test)
BOOST_AUTO_TEST_CASE(aes_gcm_kat_test)
BOOST_AUTO_TEST_CASE(argon2id_kat_test)
BOOST_AUTO_TEST_CASE(dudect_mlkem_test)
BOOST_AUTO_TEST_CASE(dudect_mldsa_sign_test)
BOOST_AUTO_TEST_CASE(pq_edge_test)
BOOST_AUTO_TEST_SUITE_END()
```

## 4. Commit series (10 commits)

Each commit compiles and passes the fc test suite; conventional-commit format `feat(fc): ...`.

| # | Spec commit | Git commit message | Contents |
|---|-------------|--------------------|----------|
| 1 | mldsa.hpp + impl | `feat(fc): add ML-DSA-87 keygen/sign/verify with hedged signing` | include/fc/crypto/mldsa.hpp, src/crypto/mldsa.cpp, backend blocks, KAT test |
| 2 | mlkem.hpp | `feat(fc): add ML-KEM-1024 keygen/encaps/decaps` | include/fc/crypto/mlkem.hpp, src/crypto/mlkem.cpp, KAT test |
| 3 | slhdsa.hpp | `feat(fc): add SLH-DSA-128s/256s agility registry types` | include/fc/crypto/slhdsa.hpp, src/crypto/slhdsa.cpp, registry-only, no account-key path |
| 4 | hybrid.hpp | `feat(fc): add SP 800-56C HKDF-SHA-384 combiner` | include/fc/crypto/hybrid.hpp, src/crypto/hybrid.cpp, KAT + edge tests |
| 5 | aes_gcm.hpp | `feat(fc): add AES-256-GCM sealed-box wrapper` | include/fc/crypto/aes_gcm.hpp, src/crypto/aes_gcm.cpp, KAT test |
| 6 | argon2id.hpp | `feat(fc): add Argon2id KDF wrapper` | include/fc/crypto/argon2id.hpp, src/crypto/argon2id.cpp, KAT test |
| 7 | value types | `feat(fc): add PQ value types with FC_REFLECT/JSON/base58` | include/fc/crypto/pq_types.hpp, src/crypto/pq_types.cpp, BTSMLD/BTSKEM prefixes, SHA-384 checksums |
| 8 | bech32m encoder | `feat(fc): add bech32m encoder for future address formats` | new bech32m files, unit test (preparation for WP-C2 addresses) |
| 9 | ACVP KAT vectors | `test(fc): wire NIST ACVP KAT vectors into test suite on all backends` | tests/crypto/pq_kat_test.cpp, backend-parametrized runner |
| 10 | dudect + edge + fixtures | `test(fc): add dudect constant-time checks, Wycheproof edge vectors, interop fixtures` | tests/crypto/dudect_*.cpp, pq_edge_test.cpp, build/fixtures/pqc/ |

## 5. Frontier warnings

The following items in FIXME.md are tagged `frontier|bow-out` and must not be implemented or hand-rolled by this agent:

| FIXME id | Item | Why frontier | Required resolution |
|----------|------|--------------|---------------------|
| ses-20261206-221006 | ML-DSA-87 constant-time signing | Side-channel resistance critical; lattice signing errors leak private keys | Use AWS-LC or OpenSSL 3.5 native ML-DSA; verify via ACVP KATs; external auditor (Cure53/NCC/Trail of Bits) review before mainnet use |
| ses-20261206-221007 | ML-KEM-1024 encaps/decaps | Constant-time KEM required; errors cause key exposure or undecryptable memos | Use AWS-LC or OpenSSL 3.5 native ML-KEM; verify via ACVP KATs |
| ses-20261206-221008 | SLH-DSA / stateful hash-based signatures | Stateful; key state reuse is catastrophic; never for account keys | Restrict to agility registry only; HSM-backed one-time state release signing (WP-C7) |

This plan respects the bow-out: fc wraps backend-native primitives and supplies value types, combiner, and tests only. No hand-rolled lattice math. A frontier-model or human expert must review the ML-DSA signing path and the ML-KEM encaps/decaps path before AX-1 is considered fully closed.
