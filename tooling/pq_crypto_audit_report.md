# PQ Crypto Deep-Dive Audit Report

**Scope:** `repos/bitshares-core/libraries/fc/` (crypto layer) +
`repos/bitshares-core/libraries/protocol/` (PQ key/signature/store types)
**Spec:** `docs/deliverable/BitShares_PQC_Build_Specification_Version_2.0.md`
**Date:** 2026-12-11
**Auditor:** Nemotron 3.5 120B (build agent)

**Exclusions:** Findings already documented in FIXME.md are NOT repeated:
- #000116 PQ memo context string mismatch (C++ vs Python)
- #000117 PQ key_id computation mismatch (resolved)
- #000118 C++ pq_memo_encrypt takes classical key (resolved)
- #000120 PQ memo wire format mismatch (resolved)
- #000121 JS serializer tag numbering shifted
- #000128 C++ dual verifier both backends same (deeper finding below: F6)
- #000143 C++ transaction authority only checks key_ref presence (resolved at check_authority level)
- #000146/000147/000148 block PQ signing and Argon2id (resolved)
- #000156/000157 pq_memo.cpp pq_key_id without tag byte

---

## Summary Table

| ID | File:Line | Spec Reference | Verdict | Finding |
|---|---|---|---|---|
| F1 | mldsa.cpp:513-524 | §3.3 FIPS 204 | GAP | `from_seed()` only implemented for OpenSSL backend; AWSLC/LIBOQS throw |
| F2 | mlkem.cpp:355-361 | §3.3 FIPS 203 | CONTRADICTS | `from_seed()` ignores seed for AWSLC and LIBOQS backends |
| F3 | slhdsa.cpp | §2.05 agility slot | GAP | No `slhdsa_private_key::generate()` or `slhdsa_keypair()` exists |
| F4 | hybrid.cpp:31-48 | §5.2, §7.1 SP 800-56C | CONTRADICTS | `hybrid_sp800_56c_combine()` does not bind public keys/ciphertexts into info |
| F5 | hybrid.cpp:211 | Appendix F.4 | CONTRADICTS | Info string reads 16 bytes from 14-byte literal (buffer overread); includes trailing NUL |
| F6 | pq_verifier.cpp:137 | §8.3 | CONTRADICTS | `dual_verification_available()` returns true for OpenSSL-only builds where both backends are the same function; `agree()` is meaningless |
| F7 | pq_memo.cpp:53-64 | §5.2 | CONTRADICTS | `derive_memo_key()` always passes empty classical secret; `hybrid` flag only changes context string, not key derivation |
| F8 | transaction.cpp:221 | §3.4 | CONTRADICTS | `check_authority` only verifies tag 0 (ML-DSA-87); hybrid (tag 3) and SLH-DSA (tag 2) signatures are not verified |
| F9 | pq_key.cpp:34 | Appendix F.3 | GAP (minor) | `from_string()` accepts any tag byte, including reserved tag 1 (ML-DSA-65), without rejection |

---

## MATCHING Items (verified correct)

These were checked and match the specification:

| Check | File:Line | Spec | Verdict |
|---|---|---|---|
| ML-DSA-87 keygen from 32-byte seed (OpenSSL) | mldsa.cpp:513-518 | §3.3 FIPS 204 | MATCH |
| ML-DSA-87 hedged signing via provider DRBG | mldsa.cpp:168-209, 536-550 | §7.2 | MATCH |
| ML-DSA-87 verify with exact size check | mldsa.cpp:596-612 | Appendix F.2 | MATCH |
| ML-KEM-1024 keygen from 64-byte seed (OpenSSL) | mlkem.cpp:347-352 | §3.3 FIPS 203 | MATCH |
| ML-KEM-1024 encaps/decaps with size checks | mlkem.cpp:138-203, 439-454 | Appendix F.2 | MATCH |
| SLH-DSA sign/verify with correct sizes | slhdsa.cpp:233-261 | Appendix F.2 | MATCH |
| `pq_public_key_type::key_id()` = SHA-256(tag \| data) | pq_key.cpp:45-52 | Appendix F.1 | MATCH |
| `pq_public_key_type::to_string()` = BTSMLD + SHA-384 checksum | pq_key.cpp:10-20 | Appendix F.3/F.4 | MATCH |
| `pq_signature_type` exact-size pack/unpack, no length prefix | pq_signature.hpp:50-113 | M.1, Appendix F.2 | MATCH |
| `pq_signature_store::add()` tag/length/duplicate/count/byte checks | pq_authorization.cpp:48-82 | M.3 | MATCH (cheap rejection by design) |
| All key/signature sizes match Appendix F.2 | Multiple | Appendix F.2 | MATCH |

---

## Detailed Findings

### F1 — `mldsa.cpp:513-524` — `from_seed()` only implemented for OpenSSL backend

**Spec (§3.3, FIPS 204):** "FIPS 204 key generation is deterministic from a 32-byte seed." The `from_seed()` API should produce deterministic keys from the caller-supplied seed on every backend.

**Code:**
```cpp
mldsa87_private_key mldsa87_private_key::from_seed( const std::array<unsigned char, 32>& seed )
{
   (void)seed;
   mldsa87_private_key sk;
#if defined(FC_PQ_BACKEND_OPENSSL)
   sk._pk_data = detail::openssl_mldsa87_keypair_from_seed( seed.data(), seed.size(), sk._data );
#else
   FC_THROW_EXCEPTION( fc::exception,
                       "mldsa87_private_key::from_seed: seed-based keygen is implemented only for the OpenSSL backend" );
#endif
   return sk;
}
```

**Verdict:** GAP — Seed-based deterministic key generation works only for the OpenSSL backend. AWSLC and LIBOQS backends throw at runtime, breaking multi-backend determinism and cross-backend key derivation (e.g., brainkey-derived PQ keys must be identical across backends per spec §3.3).

**Fix:** Implement `openssl_mldsa87_keypair_from_seed` equivalents for AWSLC (`aws_lc_mldsa87_keypair_from_seed`) and LIBOQS (`liboqs_mldsa87_keypair_from_seed`) backends, or route `from_seed()` through a common seed-based keygen path.

---

### F2 — `mlkem.cpp:347-367` — `from_seed()` ignores seed for AWSLC and LIBOQS backends

**Spec (§3.3, FIPS 203):** "FIPS 203 from a 64-byte seed" — ML-KEM-1024 key generation must be deterministic from a 64-byte seed.

**Code:**
```cpp
mlkem_decapsulation_key mlkem_decapsulation_key::from_seed( const std::array<unsigned char, 64>& seed )
{
   mlkem_decapsulation_key dk;
#if defined(FC_PQ_BACKEND_OPENSSL)
   auto kp = detail::openssl_mlkem1024_keypair_from_seed( seed.data(), seed.size() );
   ...
#elif defined(FC_PQ_BACKEND_AWSLC)
   auto kp = detail::aws_lc_mlkem1024_keypair();   // seed IGNORED
   ...
#elif defined(FC_PQ_BACKEND_LIBOQS)
   auto kp = detail::liboqs_mlkem1024_keypair();   // seed IGNORED
   ...
#endif
   return dk;
}
```

**Verdict:** CONTRADICTS spec — For AWSLC and LIBOQS backends, `from_seed()` discards the caller-supplied 64-byte seed and generates a fresh random keypair. This violates FIPS 203 deterministic key generation and means brainkey-derived ML-KEM keys differ across backends.

**Fix:** Implement `aws_lc_mlkem1024_keypair_from_seed()` and `liboqs_mlkem1024_keypair_from_seed()` that accept and use the seed parameter.

---

### F3 — `slhdsa.cpp` — No key generation function exists

**Spec (§2, Table: Account/transaction/block signatures):** SLH-DSA-128s/256s is an "opt-in escape hatch, non-CNSA, fee premium." The spec implies key generation must work for this agility slot.

**Code:** `slhdsa.cpp` defines `slhdsa_sign()` and `slhdsa_verify()` but there is no `slhdsa_private_key::generate()`, no `slhdsa_keypair()`, and no seed-based keygen. Keys can only be constructed from raw data via `slhdsa_private_key(variant, data)`.

**Verdict:** GAP — No SLH-DSA key generation path exists. Users cannot generate SLH-DSA keys through the fc API; they must supply raw key material externally.

**Fix:** Add `slhdsa_private_key::generate(slhdsa_variant)` and/or `slhdsa_keypair(variant)` functions that delegate to the backend's key generation.

---

### F4 — `hybrid.cpp:31-48` — `hybrid_sp800_56c_combine()` does not bind public keys/ciphertexts

**Spec (§5.2):** "Shared secret = HKDF-SHA-384(ss_classical \|\| ss_pq, info = context binding both public keys and both ciphertexts) during the hybrid window." Also §7.1: context must "bind both public keys and both ciphertexts to prevent key-unknown-key-share and re-encapsulation attacks."

**Code:**
```cpp
std::vector<char> hybrid_sp800_56c_combine(
   const std::vector<char>& classical_secret,
   const std::vector<char>& pq_secret,
   const std::vector<char>& context,
   size_t                   output_len )
{
   ...
   std::vector<char> ikm;
   ikm.insert( ikm.end(), classical_secret.begin(), classical_secret.end() );
   ikm.insert( ikm.end(), pq_secret.begin(), pq_secret.end() );
   return detail::hkdf_sha384_derive( ikm, /*salt=*/{}, context, output_len );
}
```

The `context` parameter is passed through verbatim. The function does not incorporate public keys or ciphertexts into the info string itself. The caller (`derive_memo_shared_secret` at hybrid.cpp:50-72) passes `context` without any key/ciphertext binding.

**Verdict:** CONTRADICTS spec — The combiner does not bind public keys or ciphertexts into the HKDF info string. Without this binding, key-unknown-key-share and re-encapsulation attacks are possible, exactly what §5.2 says the binding prevents.

**Fix:** `hybrid_sp800_56c_combine()` (or its caller) must construct the info string to include both public keys and both ciphertexts (e.g., `info = domain_string \|\| classical_pk \|\| pq_pk \|\| classical_ct \|\| pq_ct`), or accept these as parameters and bind them internally.

---

### F5 — `hybrid.cpp:211` — Buffer overread in info string construction

**Spec (Appendix F.4):** Domain separation strings are "ASCII, no trailing null, no whitespace."

**Code:**
```cpp
const std::vector<char> info( "BTS-PQ-P2P/v1", "BTS-PQ-P2P/v1" + 16 );
```

`"BTS-PQ-P2P/v1"` is a 13-character string literal stored as 14 bytes (13 chars + NUL terminator). The pointer `"BTS-PQ-P2P/v1" + 16` reads 16 bytes from the start of the literal, which is 2 bytes past the NUL terminator — a buffer overread (undefined behavior). It also includes the trailing NUL byte, contradicting Appendix F.4's "no trailing null" rule.

**Verdict:** CONTRADICTS spec — Buffer overread (reads 2 bytes beyond the string literal) and the derived `info` vector contains a trailing NUL byte, violating Appendix F.4.

**Fix:** Use `const std::vector<char> info( "BTS-PQ-P2P/v1", "BTS-PQ-P2P/v1" + 13 );` or `sizeof("BTS-PQ-P2P/v1") - 1` to capture exactly the 13 ASCII characters with no NUL.

---

### F6 — `pq_verifier.cpp:137` — `dual_verification_available()` returns true for single-backend builds

**Spec (§8.3):** "Consensus verification requires two independent implementations... Two builds of the same codebase do not satisfy the requirement." Also A3 Section 4.13: primary is vendored pinned C, second is OpenSSL 3.5 or AWS-LC.

**Code:**
```cpp
bool dual_verification_available()
{
#if defined(FC_PQ_BACKEND_OPENSSL)
   EVP_PKEY_CTX* ctx = EVP_PKEY_CTX_new_from_name( nullptr, "ML-DSA-87", nullptr );
   if ( !ctx )
      return false;
   EVP_PKEY_CTX_free( ctx );
   return true;
#else
   return false;
#endif
}
```

And `pq_dual_verify()` at line 137 sets `result.available = dual_verification_available()`. In a default OpenSSL build, both `primary_backend_verify()` and `secondary_backend_verify()` call the same `mldsa87_verify()` function (pq_verifier.cpp:20 and pq_verifier.cpp:85). `available` is true, `primary == secondary` always holds (same function), and `agree()` returns true — but this agreement is meaningless because both backends are identical.

**Verdict:** CONTRADICTS spec (deeper than FIXME #000128) — The dual verifier reports `available: true` and `agree: true` even when both backends resolve to the same OpenSSL function. There is no enforcement that the two backends are actually independent implementations.

**Fix:** `dual_verification_available()` should return true only when two genuinely independent backends are compiled (e.g., OpenSSL + liboqs, or OpenSSL + AWS-LC). Add a compile-time check that `FC_PQ_REQUIRE_DUAL_VERIFIER` implies at least two distinct backend implementations.

---

### F7 — `pq_memo.cpp:53-64` — `derive_memo_key()` always passes empty classical secret

**Spec (§5.2):** "Shared secret = HKDF-SHA-384(ss_classical \|\| ss_pq, info = context binding both public keys and both ciphertexts) during the hybrid window; pure ss_pq after sunset."

**Code:**
```cpp
std::array<unsigned char, 32> derive_memo_key( const std::array<unsigned char, 32>& ss,
                                               const std::vector<char>& context )
{
   std::vector<char> ikm( ss.begin(), ss.end() );
   auto key = fc::hybrid_sp800_56c_combine( /*classical=*/{}, ikm, context, 32 );
   ...
}
```

And `pq_memo_encrypt()` (pq_memo.cpp:108-148) never computes a classical ECDH shared secret at all. The `hybrid` parameter (line 111) only affects the context string passed to `memo_context()` (line 127), not the key derivation. In hybrid mode, `ss_classical` is empty, so the derived key is identical to pure-PQ mode.

**Verdict:** CONTRADICTS spec — Hybrid mode provides no actual hybrid protection. The classical ECDH shared secret is never computed or combined, so a memo encrypted in "hybrid" mode uses the same key as pure-PQ mode. If lattices are broken, hybrid memos are not protected by the classical leg.

**Fix:** Add an `ss_classical` parameter to `derive_memo_key()` and `pq_memo_encrypt()`. In hybrid mode, compute the classical ECDH shared secret (via `classical_priv.get_shared_secret(classical_pub)`) and pass `ss_classical \|\| ss_pq` as IKM to `hybrid_sp800_56c_combine()`.

---

### F8 — `transaction.cpp:221` — Only tag 0 (ML-DSA-87) verified in `check_authority`

**Spec (§3.4):** "A hybrid signature requires both legs... Both legs are verified. A missing, malformed or mismatched leg rejects the signature." Also: tag 2 (SLH-DSA) and tag 3 (Hybrid) are implemented signature types per Appendix F.3.

**Code:**
```cpp
for( const auto& k : auth.pq_key_auths.value )
    if( _pq_sigs )
    {
        fc::sha256 key_ref = k.first.key_id();
        const pq_signature_type* pq_sig = _pq_sigs->find_signature( key_ref );
        if( pq_sig && pq_sig->which() == 0 &&
            pq_sig->sig().size() == fc::ML_DSA_87_SIGNATURE_SIZE )
        {
            // ... ML-DSA-87 dual verification ...
        }
    }
```

Only `which() == 0` (ML-DSA-87) is verified. Tag 3 (hybrid) and tag 2 (SLH-DSA) signatures are silently skipped — they contribute zero weight to authority verification.

**Verdict:** CONTRADICTS spec — During the hybrid window, hybrid signatures (tag 3) must have both legs verified. The current code ignores them entirely, so a transaction from a PQ-only authority carrying only hybrid signatures would fail authority verification.

**Fix:** Extend the verification block to handle tag 2 (SLH-DSA via `slhdsa_verify`) and tag 3 (hybrid: verify classical 65-byte compact sig with secp256k1 AND ML-DSA-87 leg with `pq_dual_verify`), using the appropriate public key from the authority.

---

### F9 — `pq_key.cpp:34` — `from_string()` does not validate tag

**Spec (Appendix F.3):** Tag 1 (ML-DSA-65) is "Reserved, not implemented, reject with `unsupported_pq_algorithm`."

**Code:**
```cpp
pq_public_key_type pq_public_key_type::from_string( const std::string& s )
{
   ...
   uint8_t tag = bin[0];
   std::vector<char> data( bin.begin() + 1, bin.end() - 4 );
   ...
   return pq_public_key_type( tag, data );   // tag not validated
}
```

**Verdict:** GAP (minor) — `from_string()` accepts any tag byte, including reserved tag 1 (ML-DSA-65), without rejecting it. The tag validation only happens later at pack/unpack time.

**Fix:** Add a tag validation check in `from_string()` that rejects unsupported tags (1 = ML-DSA-65, any tag > 3) with `unsupported_pq_algorithm`.

---

## Appendix: Size Verification Against Appendix F.2

| Object | Spec Size | Code Size | Match? |
|---|---|---|---|
| secp256k1 public key | 33 | elliptic.hpp:23 `zero_initialized_array<unsigned char,33>` | MATCH |
| secp256k1 compact signature | 65 | elliptic.hpp:27 `zero_initialized_array<unsigned char,65>` | MATCH |
| ML-DSA-87 public key | 2592 | mldsa.hpp:15 `ML_DSA_87_PUBLIC_KEY_SIZE = 2592` | MATCH |
| ML-DSA-87 signature | 4627 | mldsa.hpp:17 `ML_DSA_87_SIGNATURE_SIZE = 4627` | MATCH |
| ML-KEM-1024 encapsulation key | 1568 | mlkem.hpp:15 `ML_KEM_1024_ENCAP_KEY_SIZE = 1568` | MATCH |
| ML-KEM-1024 ciphertext | 1568 | mlkem.hpp:17 `ML_KEM_1024_CIPHERTEXT_SIZE = 1568` | MATCH |
| ML-KEM-1024 shared secret | 32 | mlkem.hpp:18 `ML_KEM_1024_SHARED_SECRET_SIZE = 32` | MATCH |
| SLH-DSA public key | 32/64 | slhdsa.hpp:32,36 | MATCH |
| SLH-DSA signature | 7856/29792 | slhdsa.hpp:34,38 | MATCH |
| Hybrid signature | 4692 | pq_types.hpp:18 `HYBRID_SIGNATURE_SIZE = 4692` | MATCH |
| PQ key id | 32 | SHA-256 output (pq_key.cpp:51) | MATCH |
| PQ signature envelope overhead | 33 | 1 tag + 32 key_ref (pq_signature.hpp pack) | MATCH |

---

## Recommended Fix Priority

1. **F5** (hybrid.cpp:211) — Buffer overread is undefined behavior; fix immediately.
2. **F2** (mlkem.cpp:355-361) — Deterministic keygen violation affects cross-backend key derivation.
3. **F4** (hybrid.cpp:31-48) — Missing key/ciphertext binding enables key-unknown-key-share attacks.
4. **F7** (pq_memo.cpp:53-64) — Hybrid memo mode provides no actual hybrid protection.
5. **F8** (transaction.cpp:221) — Hybrid/SLH-DSA signatures not verified in authority checking.
6. **F6** (pq_verifier.cpp:137) — Dual verifier independence not enforced.
7. **F1** (mldsa.cpp:513-524) — Seed-based keygen missing for non-OpenSSL backends.
8. **F3** (slhdsa.cpp) — No SLH-DSA key generation function.
9. **F9** (pq_key.cpp:34) — Minor: tag validation in `from_string()`.
