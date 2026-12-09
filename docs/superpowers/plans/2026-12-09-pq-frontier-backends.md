# PQ Frontier Backends Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the three frontier FIXME stubs with working OpenSSL 3.5 implementations: ML-DSA-87 seed derivation and signing, ML-KEM-1024 key generation plus encapsulation/decapsulation, and SLH-DSA signing and verification, each pinned by NIST ACVP vectors.

**Architecture:** All primitives stay behind fc's existing `FC_PQ_BACKEND_OPENSSL` switch. OpenSSL's EVP provider performs the cryptography; fc only marshals seeds, keys, and messages. A generated header embeds the ACVP vectors so tests run offline.

**Tech Stack:** C++20, OpenSSL 3.5.10 EVP provider, Boost.Test, Python 3 for the vector extractor.

**Spec:** `/workspace/FIXME.md` lines 186-207 (items 221006, 221007, 221008); FIPS 204, FIPS 203, FIPS 205; `/workspace/docs/BTS-PQ-1-A3-Repair-Specification.md`.

## Global Constraints

- Toolchain floor: Ubuntu 24.04, Boost 1.83, OpenSSL 3.5 (`find_package(OpenSSL 3.5 REQUIRED)`), C++20.
- ML-DSA-87: public key 2592 bytes, secret key 4896 bytes, signature 4627 bytes, seed 32 bytes.
- ML-KEM-1024: encapsulation key 1568 bytes, decapsulation key 3168 bytes, ciphertext 1568 bytes, shared secret 32 bytes, seed 64 bytes (`d || z`).
- SLH-DSA-SHA2-128s: public key 32 bytes, secret key 64 bytes, signature 7856 bytes. SLH-DSA-SHA2-256s: 64 / 128 / 29792. SLH-DSA is stateless.
- ACVP source: `usnistgov/ACVP-Server`, `gen-val/json-files`. The actual `vsId` and `isSample` flag are recorded per source file in the generated header. ML-DSA keyGen/sigVer are vsId 42, `isSample: false`. ML-KEM encapDecap and SLH-DSA are vsId 53, `isSample: true` (NIST publishes these only as sample sets).
- No hand-rolled lattice or hash-based cryptography. No new dependency.
- Tests must fail when a backend is missing. Do not catch an exception and return early.
- Do not edit `bitshares-js/lib/serializer/src/operations.js` or `bitshares-js/lib/serializer/src/types.js`.
- Core work happens in `/workspace/repos/bitshares-core` on branch `core/pq2-protocol`. Workspace docs and tooling are committed in `/workspace` on `master`.
- Conventional commit messages, one logical change per commit.

## Review Focus

- A seed must produce a paired, usable key: `from_seed(seed).public_key()` must equal the expected public key, and calling `from_seed` twice must produce identical bytes. The existing ML-KEM `from_seed` stores the seed as the secret key and generates an unrelated keypair. Every keygen test asserts the pair and determinism.
- Malformed input must fail closed: wrong ciphertext length, wrong key length, and wrong variant must throw or return false, never read past a buffer.
- A missing OpenSSL provider must fail loudly. Tests call the primitive directly, with no try/catch skip.
- The ML-DSA secret key size changes from 4608 to 4896. Reflected private keys and codec tests must still round-trip.
- ML-KEM implicit rejection: decapsulating a ciphertext under the wrong key must return a different shared secret, not throw and not reveal which key was used.

---

### Task 1: Correct the ML-DSA-87 secret key size

**Files:**
- Modify: `repos/bitshares-core/libraries/fc/include/fc/crypto/mldsa.hpp:14-18,53-56,64-65,76`
- Modify: `repos/bitshares-core/libraries/fc/tests/crypto/pq_kat_test.cpp:23-41`
- Modify: `/workspace/docs/wp-c1-implementation-plan.md:35,57`

**Interfaces:**
- Consumes: nothing.
- Produces: `fc::ML_DSA_87_SECRET_KEY_SIZE == 4896`, matching `mldsa87_private_key::data().size()` from the OpenSSL backend.

- [ ] **Step 1: Write the failing test**

In `pq_kat_test.cpp`, add at the start of `ml_dsa_87_kat_test`:

```cpp
BOOST_CHECK_EQUAL( fc::ML_DSA_87_SECRET_KEY_SIZE, 4896u );
auto kp = fc::mldsa87_private_key::generate();
BOOST_CHECK_EQUAL( kp.data().size(), 4896u );
BOOST_CHECK_EQUAL( kp.data_size(), 4896u );
```

- [ ] **Step 2: Run the test to verify it fails**

```bash
cd /workspace/repos/bitshares-core
cmake --build build --target all_tests -j"$(nproc)"
./build/libraries/fc/tests/all_tests --run_test=ml_dsa_87_kat_test
```

Expected: FAIL with `check 4608 == 4896` on the first assertion.

- [ ] **Step 3: Implement the correction**

Set `ML_DSA_87_SECRET_KEY_SIZE = 4896`. Change every 4608 comment in the header to 4896. In `docs/wp-c1-implementation-plan.md`, change both occurrences to 4896.

- [ ] **Step 4: Run the test to verify it passes**

```bash
./build/libraries/fc/tests/all_tests --run_test=ml_dsa_87_kat_test
```

Expected: `*** No errors detected`.

- [ ] **Step 5: Commit**

```bash
cd /workspace/repos/bitshares-core
git add libraries/fc/include/fc/crypto/mldsa.hpp libraries/fc/tests/crypto/pq_kat_test.cpp
git commit -m "fix(fc): correct ML-DSA-87 secret key size to 4896"
cd /workspace
git add docs/wp-c1-implementation-plan.md
git commit -m "docs: correct ML-DSA-87 secret key size in WP-C1 plan"
```

---

### Task 2: Extract and embed NIST ACVP vectors

**Files:**
- Create: `/workspace/tooling/extract_acvp_vectors.py`
- Create: `repos/bitshares-core/libraries/fc/tests/crypto/pq_acvp_vectors.hpp`
- Add: `/workspace/tooling/openssl_pq_kat_probe.c`
- Add: `/workspace/tooling/openssl_pq_acvp_verify_probe.c`

**Interfaces:**
- Consumes: `prompt.json` and `expectedResults.json` from six ACVP directories.
- Produces: a header named `pq_acvp_vectors.hpp` with `inline constexpr char` hex strings in namespace `fc_acvp`:
  `ML_DSA_87_KEYGEN_SEED`, `ML_DSA_87_KEYGEN_PK`, `ML_DSA_87_KEYGEN_SK`,
  `ML_DSA_87_SIGVER_PK`, `ML_DSA_87_SIGVER_MSG`, `ML_DSA_87_SIGVER_SIG`,
  `ML_KEM_1024_KEYGEN_SEED`, `ML_KEM_1024_KEYGEN_EK`, `ML_KEM_1024_KEYGEN_DK`,
  `ML_KEM_1024_DECAPS_DK`, `ML_KEM_1024_DECAPS_CT`, `ML_KEM_1024_DECAPS_SS`,
  `SLH_DSA_128S_KEYGEN_PK`, `SLH_DSA_128S_KEYGEN_SK`,
  `SLH_DSA_128S_SIGVER_PK`, `SLH_DSA_128S_SIGVER_MSG`, `SLH_DSA_128S_SIGVER_SIG`.

- [ ] **Step 1: Write the extractor**

`extract_acvp_vectors.py` takes `--acvp-dir` and `--output`. It selects these exact vectors, asserts the expected `testPassed` value, and fails with a non-zero exit on any missing field:

| Directory | Parameter set | Selector | Fields |
|---|---|---|---|
| `ML-DSA-keyGen-FIPS204` | `ML-DSA-87` | `tcId 51` | `seed`, expected `pk`, `sk` |
| `ML-DSA-sigVer-FIPS204` | `ML-DSA-87` | `tcId 72` | `pk`, `message`, `signature`, expected `testPassed == false` |
| `ML-KEM-keyGen-FIPS203` | `ML-KEM-1024` | `tcId 51` | `seed`, expected `ek`, `dk` |
| `ML-KEM-encapDecap-FIPS203` | `ML-KEM-1024`, `function == decapsulation` | `tcId 96` | `dk`, `c`, expected `k` |
| `SLH-DSA-keyGen-FIPS205` | `SLH-DSA-SHA2-128s` | `tcId 1` | expected `pk`, `sk` |
| `SLH-DSA-sigVer-FIPS205` | `SLH-DSA-SHA2-128s` | `tcId 266` | `pk`, `message`, `signature`, expected `testPassed == false` |

The header comment records the source directory names, the actual `vsId` and `isSample` value, the retrieval date, and the full SHA-384 of both input files for every vector. Emit each hex string as adjacent 100-character string literals.

- [ ] **Step 2: Generate the header**

```bash
cd /workspace
python3 tooling/extract_acvp_vectors.py \
  --acvp-dir /tmp/pq_acvp \
  --output repos/bitshares-core/libraries/fc/tests/crypto/pq_acvp_vectors.hpp
```

Expected sizes after hex decoding: ML-DSA seed 32, pk 2592, sk 4896; ML-KEM seed 64, ek 1568, dk 3168, ct 1568, ss 32; SLH-DSA pk 32, sk 64. The extractor prints each field name with its decoded length; check those lines.

- [ ] **Step 3: Verify generation is reproducible**

```bash
sha384sum repos/bitshares-core/libraries/fc/tests/crypto/pq_acvp_vectors.hpp
python3 tooling/extract_acvp_vectors.py --acvp-dir /tmp/pq_acvp \
  --output repos/bitshares-core/libraries/fc/tests/crypto/pq_acvp_vectors.hpp
sha384sum repos/bitshares-core/libraries/fc/tests/crypto/pq_acvp_vectors.hpp
```

Expected: identical digests.

- [ ] **Step 4: Commit tooling, then the generated header**

```bash
cd /workspace
git add tooling/extract_acvp_vectors.py tooling/openssl_pq_kat_probe.c tooling/openssl_pq_acvp_verify_probe.c
git commit -m "feat(tooling): add ACVP vector extractor for PQ backends"
cd /workspace/repos/bitshares-core
git add libraries/fc/tests/crypto/pq_acvp_vectors.hpp
git commit -m "test(fc): embed NIST ACVP vectors for PQ frontier KATs"
```

---

### Task 3: ML-DSA-87 seeded key generation and signing

**Files:**
- Modify: `repos/bitshares-core/libraries/fc/src/crypto/mldsa.cpp:43-109,230-278`
- Modify: `repos/bitshares-core/libraries/fc/include/fc/crypto/mldsa.hpp:50-83`
- Create: `repos/bitshares-core/libraries/fc/tests/crypto/pq_acvp_kat_test.cpp`
- Modify: `repos/bitshares-core/libraries/fc/tests/CMakeLists.txt:32-46`

**Interfaces:**
- Consumes: `fc_acvp::ML_DSA_87_*` from Task 2.
- Produces:
  - `mldsa87_private_key mldsa87_private_key::from_seed(const std::array<unsigned char, 32>& seed)`
  - `inline std::vector<char> detail::openssl_mldsa87_keypair_from_seed(const unsigned char* seed, size_t seed_len, std::vector<char>& sk_out)` returning the public key.

- [ ] **Step 1: Add the new test file with three failing tests**

Create `pq_acvp_kat_test.cpp` with includes for `<boost/test/unit_test.hpp>`, `<fc/crypto/mldsa.hpp>`, `<fc/crypto/mlkem.hpp>`, `<fc/crypto/slhdsa.hpp>`, `<fc/exception/exception.hpp>`, `"pq_acvp_vectors.hpp"`, `<algorithm>`, `<array>`, `<cstring>`, `<stdexcept>`, and `<vector>`. Add a local `from_hex(const char*)` that throws `std::runtime_error` on odd length or a non-hex character.

```cpp
BOOST_AUTO_TEST_CASE( acvp_ml_dsa_87_keygen_from_seed )
{
   auto seed_bytes = from_hex( fc_acvp::ML_DSA_87_KEYGEN_SEED );
   BOOST_REQUIRE_EQUAL( seed_bytes.size(), 32u );
   std::array<unsigned char, 32> seed;
   std::copy( seed_bytes.begin(), seed_bytes.end(), seed.begin() );

   auto sk = fc::mldsa87_private_key::from_seed( seed );
   auto pk = sk.public_key();
   auto expected_pk = from_hex( fc_acvp::ML_DSA_87_KEYGEN_PK );
   auto expected_sk = from_hex( fc_acvp::ML_DSA_87_KEYGEN_SK );

   BOOST_CHECK_EQUAL_COLLECTIONS( sk.data().begin(), sk.data().end(),
                                  expected_sk.begin(), expected_sk.end() );
   BOOST_CHECK_EQUAL_COLLECTIONS( pk.data().begin(), pk.data().end(),
                                  expected_pk.begin(), expected_pk.end() );

   auto sk2 = fc::mldsa87_private_key::from_seed( seed );
   BOOST_CHECK( sk.data() == sk2.data() );
   BOOST_CHECK( pk == sk2.public_key() );
}

BOOST_AUTO_TEST_CASE( acvp_ml_dsa_87_sign_verify_roundtrip )
{
   auto seed_bytes = from_hex( fc_acvp::ML_DSA_87_KEYGEN_SEED );
   std::array<unsigned char, 32> seed;
   std::copy( seed_bytes.begin(), seed_bytes.end(), seed.begin() );
   auto sk = fc::mldsa87_private_key::from_seed( seed );

   std::vector<char> message( { 'b', 't', 's', '-', 'p', 'q', '-', 'k', 'a', 't' } );
   auto sig = sk.sign( message );
   BOOST_CHECK_EQUAL( sig.size(), fc::ML_DSA_87_SIGNATURE_SIZE );
   BOOST_CHECK( fc::mldsa87_verify( sk.public_key(), message, sig ) );

   message[0] ^= 0x01;
   BOOST_CHECK( !fc::mldsa87_verify( sk.public_key(), message, sig ) );
}

BOOST_AUTO_TEST_CASE( acvp_ml_dsa_87_rejects_invalid_signature )
{
   auto pk_data = from_hex( fc_acvp::ML_DSA_87_SIGVER_PK );
   auto message = from_hex( fc_acvp::ML_DSA_87_SIGVER_MSG );
   auto signature = from_hex( fc_acvp::ML_DSA_87_SIGVER_SIG );
   fc::mldsa87_public_key pk( pk_data );
   BOOST_CHECK( !fc::mldsa87_verify( pk, message, signature ) );
}
```

Add `crypto/pq_acvp_kat_test.cpp` to the `all_tests` source list in `tests/CMakeLists.txt`.

- [ ] **Step 2: Run the tests to verify they fail**

```bash
cd /workspace/repos/bitshares-core
cmake --build build --target all_tests -j"$(nproc)"
./build/libraries/fc/tests/all_tests \
  --run_test=acvp_ml_dsa_87_keygen_from_seed,acvp_ml_dsa_87_sign_verify_roundtrip,acvp_ml_dsa_87_rejects_invalid_signature
```

Expected: the first two cases fail with `deterministic seed-based keygen not supported by OpenSSL backend`. The third case passes.

- [ ] **Step 3: Implement seed-based keygen**

In `mldsa.cpp`, add a raw-key export helper pair and `openssl_mldsa87_keypair_from_seed`. The seed is passed as `OSSL_PKEY_PARAM_ML_DSA_SEED` through `OSSL_PARAM_construct_octet_string` to `EVP_PKEY_CTX_set_params` after `EVP_PKEY_keygen_init`, then `EVP_PKEY_generate`. Export the private key to `sk_out` and return the raw public key.

`from_seed` calls that helper under `FC_PQ_BACKEND_OPENSSL` and fills both `_data` and `_pk_data`. The AWS-LC and liboqs branches keep throwing, since no implementation exists for them.

- [ ] **Step 4: Remove the no-op entropy computation**

OpenSSL's ML-DSA provider performs FIPS 204 hedged signing internally with its DRBG. The current `sign()` spends one SHA-384 over the secret key, message, and a fresh nonce, then discards the result. Delete the `RAND_bytes` and `SHA384_*` block and call the backend directly. Mark the unused `entropy` parameter `(void)entropy;` in `openssl_mldsa87_sign` and the unused `extra_entropy` parameter `(void)extra_entropy;` in `mldsa87_sign_hedged`. Remove includes that become unused (`<openssl/rand.h>`, `<openssl/sha.h>`, `<fc/crypto/sha256.hpp>`, `<fc/crypto/hmac.hpp>`). In the header, state that `extra_entropy` is reserved and that the OpenSSL backend uses the provider's DRBG. Delete the stale comment above `ml_dsa_87_kat_test` that says seed-based keygen needs liboqs.

- [ ] **Step 5: Run the tests to verify they pass**

```bash
./build/libraries/fc/tests/all_tests \
  --run_test=acvp_ml_dsa_87_keygen_from_seed,acvp_ml_dsa_87_sign_verify_roundtrip,acvp_ml_dsa_87_rejects_invalid_signature,ml_dsa_87_kat_test
```

Expected: `*** No errors detected`.

- [ ] **Step 6: Commit**

```bash
git add libraries/fc/src/crypto/mldsa.cpp libraries/fc/include/fc/crypto/mldsa.hpp \
        libraries/fc/tests/crypto/pq_acvp_kat_test.cpp libraries/fc/tests/CMakeLists.txt
git commit -m "feat(fc): implement ML-DSA-87 seeded keygen on OpenSSL"
```

---

### Task 4: ML-KEM-1024 key generation, encapsulation, and decapsulation

**Files:**
- Modify: `repos/bitshares-core/libraries/fc/src/crypto/mlkem.cpp:19-36,110-216`
- Modify: `repos/bitshares-core/libraries/fc/include/fc/crypto/mlkem.hpp:56-81`
- Modify: `repos/bitshares-core/libraries/fc/tests/crypto/pq_acvp_kat_test.cpp`
- Modify: `repos/bitshares-core/libraries/fc/tests/crypto/pq_kat_test.cpp:46-68`

**Interfaces:**
- Consumes: `fc_acvp::ML_KEM_1024_*` from Task 2.
- Produces:
  - `static mlkem_decapsulation_key mlkem_decapsulation_key::from_data(const std::vector<char>& dk)`
  - `inline std::pair<std::vector<char>, std::vector<char>> detail::openssl_mlkem1024_keypair_from_seed(const unsigned char* seed, size_t seed_len)` returning `(ek, dk)`.

- [ ] **Step 1: Add five failing tests**

```cpp
BOOST_AUTO_TEST_CASE( acvp_ml_kem_1024_keygen_from_seed )
{
   auto seed_bytes = from_hex( fc_acvp::ML_KEM_1024_KEYGEN_SEED );
   BOOST_REQUIRE_EQUAL( seed_bytes.size(), 64u );
   std::array<unsigned char, 64> seed;
   std::copy( seed_bytes.begin(), seed_bytes.end(), seed.begin() );

   auto dk = fc::mlkem_decapsulation_key::from_seed( seed );
   auto expected_dk = from_hex( fc_acvp::ML_KEM_1024_KEYGEN_DK );
   auto expected_ek = from_hex( fc_acvp::ML_KEM_1024_KEYGEN_EK );
   BOOST_CHECK_EQUAL_COLLECTIONS( dk.data().begin(), dk.data().end(),
                                  expected_dk.begin(), expected_dk.end() );
   auto ek = dk.public_key();
   BOOST_CHECK_EQUAL_COLLECTIONS( ek.data().begin(), ek.data().end(),
                                  expected_ek.begin(), expected_ek.end() );

   auto dk2 = fc::mlkem_decapsulation_key::from_seed( seed );
   BOOST_CHECK( dk.data() == dk2.data() );
   BOOST_CHECK( ek == dk2.public_key() );
}

BOOST_AUTO_TEST_CASE( acvp_ml_kem_1024_decapsulates_known_ciphertext )
{
   auto dk_bytes = from_hex( fc_acvp::ML_KEM_1024_DECAPS_DK );
   auto ct = from_hex( fc_acvp::ML_KEM_1024_DECAPS_CT );
   auto expected_ss = from_hex( fc_acvp::ML_KEM_1024_DECAPS_SS );
   auto dk = fc::mlkem_decapsulation_key::from_data( dk_bytes );
   auto ss = fc::mlkem1024_decaps( dk, ct );
   BOOST_CHECK_EQUAL_COLLECTIONS( ss.begin(), ss.end(),
                                  expected_ss.begin(), expected_ss.end() );
}

BOOST_AUTO_TEST_CASE( ml_kem_1024_encaps_decaps_roundtrip )
{
   auto kp = fc::mlkem1024_keypair();
   auto enc = fc::mlkem1024_encaps( kp.first );
   BOOST_CHECK_EQUAL( enc.ciphertext.size(), fc::ML_KEM_1024_CIPHERTEXT_SIZE );
   auto ss = fc::mlkem1024_decaps( kp.second, enc.ciphertext );
   BOOST_CHECK_EQUAL_COLLECTIONS( ss.begin(), ss.end(),
                                  enc.shared_secret.begin(), enc.shared_secret.end() );
}

BOOST_AUTO_TEST_CASE( ml_kem_1024_rejects_wrong_ciphertext_size )
{
   auto kp = fc::mlkem1024_keypair();
   std::vector<char> bad( fc::ML_KEM_1024_CIPHERTEXT_SIZE - 1, 0 );
   BOOST_CHECK_THROW( fc::mlkem1024_decaps( kp.second, bad ), fc::exception );
}
BOOST_AUTO_TEST_CASE( ml_kem_1024_implicit_rejection_differs )
{
   auto a = fc::mlkem1024_keypair();
   auto b = fc::mlkem1024_keypair();
   auto enc = fc::mlkem1024_encaps( a.first );
   auto ss = fc::mlkem1024_decaps( b.second, enc.ciphertext );
   BOOST_CHECK( ss != enc.shared_secret );
}
```

Rewrite the existing `ml_kem_1024_kat_test` in `pq_kat_test.cpp` to remove the try/catch skip and its stale "requires liboqs or AWS-LC" comment. Keep the size and round-trip assertions.

- [ ] **Step 2: Run the tests to verify they fail**

```bash
cd /workspace/repos/bitshares-core
cmake --build build --target all_tests -j"$(nproc)"
./build/libraries/fc/tests/all_tests \
  --run_test=acvp_ml_kem_1024_keygen_from_seed,acvp_ml_kem_1024_decapsulates_known_ciphertext,ml_kem_1024_encaps_decaps_roundtrip,ml_kem_1024_rejects_wrong_ciphertext_size,ml_kem_1024_implicit_rejection_differs
```

Expected: the build fails with `from_data is not a member of fc::mlkem_decapsulation_key`; that is the first failure. Once the declaration exists but the EVP calls are still stubs, the run fails with `ML-KEM not available in OpenSSL backend` or a key mismatch.

- [ ] **Step 3: Implement the OpenSSL backend**

Replace the four stubs in `detail` with EVP calls. Add `<openssl/evp.h>`, `<openssl/core_names.h>`, and `<openssl/params.h>` to `mlkem.cpp`.

- `openssl_mlkem1024_available()` creates and frees an `EVP_PKEY_CTX` for `"ML-KEM-1024"`.
- Key generation uses `EVP_PKEY_CTX_new_from_name`, `EVP_PKEY_keygen_init`, optional `OSSL_PKEY_PARAM_ML_KEM_SEED` (`OSSL_PARAM_construct_octet_string`), `EVP_PKEY_generate`, then raw export of the private and public keys.
- Encapsulation imports the raw public key with `EVP_PKEY_new_raw_public_key_ex(nullptr, "ML-KEM-1024", nullptr, ...)`, runs `EVP_PKEY_encapsulate_init`, queries both lengths with `EVP_PKEY_encapsulate(ctx, nullptr, &ct_len, nullptr, &ss_len)`, allocates, and calls it again.
- Decapsulation imports the raw private key with `EVP_PKEY_new_raw_private_key_ex`, runs `EVP_PKEY_decapsulate_init`, queries the secret length with `EVP_PKEY_decapsulate(ctx, nullptr, &ss_len, ...)`, allocates, and calls it again to recover the shared secret. Throw `fc::exception` on any EVP failure.

`from_seed` calls the seeded keypair helper and stores the real `(ek, dk)`. It must not store the seed as `_data`.

`from_data` validates `dk.size() == 3168`, copies it to `_data`, and extracts `_ek` from offset `ML_KEM_1024_DECAP_KEY_SIZE - ML_KEM_1024_ENCAP_KEY_SIZE - 64` (1536), the start of the `ek` field in the FIPS 203 decapsulation key layout `dkPKE || ek || H(ek) || z`.

- [ ] **Step 4: Run the tests to verify they pass**

```bash
./build/libraries/fc/tests/all_tests \
  --run_test=acvp_ml_kem_1024_keygen_from_seed,acvp_ml_kem_1024_decapsulates_known_ciphertext,ml_kem_1024_encaps_decaps_roundtrip,ml_kem_1024_rejects_wrong_ciphertext_size,ml_kem_1024_implicit_rejection_differs,ml_kem_1024_kat_test
```

Expected: `*** No errors detected`.

- [ ] **Step 5: Commit**

```bash
git add libraries/fc/src/crypto/mlkem.cpp libraries/fc/include/fc/crypto/mlkem.hpp \
        libraries/fc/tests/crypto/pq_acvp_kat_test.cpp libraries/fc/tests/crypto/pq_kat_test.cpp
git commit -m "feat(fc): implement ML-KEM-1024 on OpenSSL"
```

---

### Task 5: SLH-DSA signing and verification

**Files:**
- Modify: `repos/bitshares-core/libraries/fc/src/crypto/slhdsa.cpp:17-34,116-144`
- Modify: `repos/bitshares-core/libraries/fc/include/fc/crypto/slhdsa.hpp:13-15,32-38,85-88`
- Modify: `repos/bitshares-core/libraries/fc/tests/crypto/pq_acvp_kat_test.cpp`
- Modify: `repos/bitshares-core/libraries/fc/tests/crypto/pq_kat_test.cpp:70-102`

**Interfaces:**
- Consumes: `fc_acvp::SLH_DSA_128S_*` from Task 2.
- Produces: working `slhdsa_sign(const slhdsa_private_key&, const std::vector<char>&, size_t&)` and `slhdsa_verify(const slhdsa_public_key&, const std::vector<char>&, const std::vector<char>&)` for both variants.

- [ ] **Step 1: Add three failing tests**

```cpp
BOOST_AUTO_TEST_CASE( acvp_slhdsa_128s_sign_verify_roundtrip )
{
   auto pk_data = from_hex( fc_acvp::SLH_DSA_128S_KEYGEN_PK );
   auto sk_data = from_hex( fc_acvp::SLH_DSA_128S_KEYGEN_SK );
   fc::slhdsa_public_key pk( fc::slhdsa_variant::slhdsa_128s, pk_data );
   fc::slhdsa_private_key sk( fc::slhdsa_variant::slhdsa_128s, sk_data );

   std::vector<char> message( { 'b', 't', 's', '-', 's', 'l', 'h' } );
   size_t context_slot = 0;
   auto sig = fc::slhdsa_sign( sk, message, context_slot );
   BOOST_CHECK_EQUAL( sig.size(), fc::SLH_DSA_128S_SIGNATURE_SIZE );
   BOOST_CHECK( fc::slhdsa_verify( pk, message, sig ) );

   message[0] ^= 0x01;
   BOOST_CHECK( !fc::slhdsa_verify( pk, message, sig ) );
}

BOOST_AUTO_TEST_CASE( acvp_slhdsa_128s_rejects_invalid_signature )
{
   auto pk_data = from_hex( fc_acvp::SLH_DSA_128S_SIGVER_PK );
   auto message = from_hex( fc_acvp::SLH_DSA_128S_SIGVER_MSG );
   auto signature = from_hex( fc_acvp::SLH_DSA_128S_SIGVER_SIG );
   fc::slhdsa_public_key pk( fc::slhdsa_variant::slhdsa_128s, pk_data );
   BOOST_CHECK( !fc::slhdsa_verify( pk, message, signature ) );
}

BOOST_AUTO_TEST_CASE( slhdsa_rejects_wrong_key_length )
{
   BOOST_CHECK_THROW(
      fc::slhdsa_public_key( fc::slhdsa_variant::slhdsa_128s,
                             std::vector<char>( 31, 0 ) ),
      fc::exception );
}
```

Delete the stub-skipping `slhdsa_128s_kat_test` from `pq_kat_test.cpp`; its coverage moves to these tests.

- [ ] **Step 2: Run the tests to verify they fail**

```bash
cd /workspace/repos/bitshares-core
cmake --build build --target all_tests -j"$(nproc)"
./build/libraries/fc/tests/all_tests \
  --run_test=acvp_slhdsa_128s_sign_verify_roundtrip,acvp_slhdsa_128s_rejects_invalid_signature,slhdsa_rejects_wrong_key_length
```

Expected: both ACVP cases fail with `SLH-DSA not available in OpenSSL backend`. The length check passes.

- [ ] **Step 3: Implement the OpenSSL backend**

Map `slhdsa_variant::slhdsa_128s` to `"SLH-DSA-SHA2-128s"` and `slhdsa_256s` to `"SLH-DSA-SHA2-256s"`. Add `<openssl/evp.h>` to `slhdsa.cpp`. `available(v)` creates and frees an `EVP_PKEY_CTX` for that name.

Signing imports the raw private key with `EVP_PKEY_new_raw_private_key_ex`, then calls `EVP_DigestSignInit(ctx, nullptr, nullptr, nullptr, pkey)`, a length query with `EVP_DigestSign(ctx, nullptr, &len, ...)`, and the real call. Verification follows the same pattern with `EVP_PKEY_new_raw_public_key_ex` and `EVP_DigestVerify`, returning false on any import or init failure.

`context_slot` is not a FIPS 205 context string and must not be passed to OpenSSL. Write `(void)context_slot;`.

- [ ] **Step 4: Correct the statelessness documentation**

In `slhdsa.hpp`, replace the "Stateful: key-state reuse is catastrophic" comment with: "SLH-DSA is stateless. The registry-only restriction is policy: this program limits SLH-DSA to the agility slot and release signing." Mark the signature-size constants as exact, not approximate. Rename the stale comment on `slhdsa_sign` to say the `context_slot` argument is reserved for API compatibility and is not used.

- [ ] **Step 5: Run the tests to verify they pass**

```bash
./build/libraries/fc/tests/all_tests \
  --run_test=acvp_slhdsa_128s_sign_verify_roundtrip,acvp_slhdsa_128s_rejects_invalid_signature,slhdsa_rejects_wrong_key_length
```

Expected: `*** No errors detected`.

- [ ] **Step 6: Commit**

```bash
git add libraries/fc/src/crypto/slhdsa.cpp libraries/fc/include/fc/crypto/slhdsa.hpp \
        libraries/fc/tests/crypto/pq_acvp_kat_test.cpp libraries/fc/tests/crypto/pq_kat_test.cpp
git commit -m "feat(fc): implement SLH-DSA sign and verify on OpenSSL"
```

---

### Task 6: Close the FIXME items and update status documents

**Files:**
- Modify: `/workspace/FIXME.md:186-207`
- Modify: `/workspace/TODO.md` (new Frontier section before `## Phase 7: Fix Me`)
- Modify: `/workspace/AGENTS.md:300`

**Interfaces:**
- Consumes: the commits and test evidence from Tasks 1-5.
- Produces: no code.

- [ ] **Step 1: Move the three FIXME items to Resolved Items**

For each of 221006, 221007, 221008, replace the unchecked entry with a checked entry under `## Resolved Items` that states:

- What now works and which OpenSSL primitive provides it.
- The ACVP vector that pins it (`vsId 42`, tcId, parameter set).
- The commit that implemented it.
- The exact verification command and its result.
- For 221008, correct the false claim: SLH-DSA is stateless; the stateful concern belongs to LMS/XMSS. The registry-only restriction is policy.
- Record that the ACVP positive signature-verification vectors for ML-DSA-87 and SLH-DSA-128s use a non-empty FIPS context string, which the current fc API does not expose. Key derivation is pinned byte-for-byte by ACVP keyGen; acceptance is covered by a sign/verify round-trip.

Do not delete the original context or tags. Leave the separate `FIXME-ses-20261206-221006 Confidential operations deprecation` entry further down the file untouched; it is a duplicate ID for unrelated work.

- [ ] **Step 2: Add the Frontier section to TODO.md**

```markdown
## Frontier Items (resolved 2026-12-09)

- [x] FIXME-221006: ML-DSA-87 signing via OpenSSL EVP, ACVP keyGen and sigVer KATs — commit <sha>
- [x] FIXME-221007: ML-KEM-1024 keygen/encaps/decaps via OpenSSL EVP, ACVP keyGen and decaps KATs — commit <sha>
- [x] FIXME-221008: SLH-DSA-128s sign/verify via OpenSSL EVP, ACVP KATs, statelessness docs corrected — commit <sha>
```

Replace `<sha>` with the actual short hashes.

- [ ] **Step 3: Update the WP-C1 status paragraph**

In `AGENTS.md`, replace "ML-KEM/SLH-DSA/Argon2id skip gracefully (OpenSSL 3.5 lacks them — documented limitation)" with the current truth: ML-DSA-87, ML-KEM-1024, and SLH-DSA-128s are implemented on the OpenSSL 3.5 provider and pinned by NIST ACVP vectors; Argon2id remains unavailable on this backend.

- [ ] **Step 4: Commit**

```bash
cd /workspace
git add FIXME.md TODO.md AGENTS.md
git commit -m "docs: resolve PQ frontier FIXMEs and update status"
```

---

### Task 7: Full verification

**Files:** none. This task produces evidence only.

**Interfaces:**
- Consumes: all previous tasks.
- Produces: recorded command output proving the backends and the PQ memo path work.

- [ ] **Step 1: Rebuild both test binaries**

```bash
cd /workspace/repos/bitshares-core
cmake --build build --target all_tests -j"$(nproc)"
cmake --build build --target chain_test -j"$(nproc)"
```

Expected: both link with zero errors.

- [ ] **Step 2: Run every PQ test in fc**

```bash
./build/libraries/fc/tests/all_tests \
  --run_test=ml_dsa_87_kat_test,ml_kem_1024_kat_test,pq_types_test,hybrid_signature_test,mldsa87_constant_time_test,acvp_ml_dsa_87_keygen_from_seed,acvp_ml_dsa_87_sign_verify_roundtrip,acvp_ml_dsa_87_rejects_invalid_signature,acvp_ml_kem_1024_keygen_from_seed,acvp_ml_kem_1024_decapsulates_known_ciphertext,ml_kem_1024_encaps_decaps_roundtrip,ml_kem_1024_rejects_wrong_ciphertext_size,ml_kem_1024_implicit_rejection_differs,acvp_slhdsa_128s_sign_verify_roundtrip,acvp_slhdsa_128s_rejects_invalid_signature,slhdsa_rejects_wrong_key_length
```

Expected: `*** No errors detected`.

- [ ] **Step 3: Run the PQ memo tests that the KEM stub previously blocked**

```bash
./build/tests/chain_test \
  --run_test=encryption_failure_never_falls_back,wrong_key_fails_closed,tampered_ciphertext_fails_closed,tampered_kem_ciphertext_fails_closed,multiple_memos_different_keys,key_id_matches_sender_public_key
```

Expected: `*** No errors detected`. Before Task 4, the first case fails with `openssl_mlkem1024_keypair: ML-KEM not available in OpenSSL backend`.

- [ ] **Step 4: Run the serialization tests that cover reflected private keys**

```bash
./build/libraries/fc/tests/all_tests \
  --run_test=pq_codec_has_no_length_prefix,pq_codec_rejects_truncated_input,pq_codec_round_trips_every_type
./build/libraries/fc/tests/all_tests \
  --run_test=both_backends_agree_on_kat,injected_fault_detected,dual_verification_available_test,pq_single_verify_test
```

Expected: both invocations pass. If either fails on key size, fix the fixture rather than reverting the 4896 constant.

- [ ] **Step 5: Record evidence**

```bash
FC_FILTER="ml_dsa_87_kat_test,ml_kem_1024_kat_test,pq_types_test,hybrid_signature_test,mldsa87_constant_time_test,acvp_ml_dsa_87_keygen_from_seed,acvp_ml_dsa_87_sign_verify_roundtrip,acvp_ml_dsa_87_rejects_invalid_signature,acvp_ml_kem_1024_keygen_from_seed,acvp_ml_kem_1024_decapsulates_known_ciphertext,ml_kem_1024_encaps_decaps_roundtrip,ml_kem_1024_rejects_wrong_ciphertext_size,ml_kem_1024_implicit_rejection_differs,acvp_slhdsa_128s_sign_verify_roundtrip,acvp_slhdsa_128s_rejects_invalid_signature,slhdsa_rejects_wrong_key_length"
CHAIN_FILTER="encryption_failure_never_falls_back,wrong_key_fails_closed,tampered_ciphertext_fails_closed,tampered_kem_ciphertext_fails_closed,multiple_memos_different_keys,key_id_matches_sender_public_key"
mkdir -p /workspace/build/evidence
{
  date -u
  git -C /workspace/repos/bitshares-core rev-parse HEAD
  ./build/libraries/fc/tests/all_tests --run_test="$FC_FILTER" 2>&1 | tail -5
  ./build/tests/chain_test --run_test="$CHAIN_FILTER" 2>&1 | tail -5
} > /workspace/build/evidence/frontier-backends-2026-12-09.txt
```

`build/` is gitignored; the evidence file stays local.

- [ ] **Step 6: Update the TODO evidence line and commit**

Add the evidence path and the two pass counts to the Frontier section in `TODO.md`, then:

```bash
cd /workspace
git add TODO.md
git commit -m "docs: record frontier backend verification evidence"
```

---

## Self-Review Notes

- Spec coverage: 221006 maps to Task 3, 221007 to Task 4, 221008 to Task 5. The wrong 4608 constant is Task 1. The ACVP requirement in 221007 is Task 2 plus the decaps KAT in Task 4. Documentation truth is Task 6.
- The current ML-KEM `from_seed` bug is covered by the keygen test's equality on `dk.data()` and `public_key()`, not just a size check.
- Positive external signature vectors for ML-DSA-87 and SLH-DSA-128s do not exist with an empty context in the selected ACVP files. The plan verifies key derivation byte-for-byte against ACVP, verifies rejection against an ACVP invalid signature, and covers acceptance with a sign/verify round-trip using ACVP key material. This limitation is recorded in the Task 6 FIXME resolution.
