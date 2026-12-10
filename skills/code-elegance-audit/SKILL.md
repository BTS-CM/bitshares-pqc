---
name: code-elegance-audit
description: >
  Use when auditing for "hacky solutions" — code that works but could be
  implemented more elegantly, or via a reliable dependency the project already
  uses. Checks for reinvented wheels, awkward patterns, missing abstractions,
  and deviations from idiomatic usage of existing libraries (Boost, fc, OpenSSL,
  @noble, pyca/cryptography, etc.). Applies to all repos: bitshares-core,
  bitshares-js, python-bitshares.
version: 1.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# Code Elegance Audit (Hacky Solution Detection)

## Overview

This skill reviews code for implementations that are functionally correct but
structurally "hacky" — they reinvent standard library or dependency
functionality, use awkward patterns when cleaner abstractions exist, or miss
opportunities to leverage reliable dependencies the project already pulls in.

It is **not** a style guide; it targets structural inelegance that increases
maintenance burden, bug surface, or cognitive load.

## When to Use

- Before declaring any feature branch complete (all repos)
- After implementing new cryptographic primitives or protocol types
- When reviewing wallet, memo, P2P, or consensus code paths
- As a gate before any merge to mainline branches

## What This Skill Covers

| Category | Examples |
|----------|----------|
| **Reinvented wheels** | Manual base58/base64 when fc/Boost provides it; custom hex when `<iomanip>` or fc does it; hand-rolled CBOR when fc::raw does it |
| **Missing std/Boost abstractions** | Raw loops where `std::transform`/`std::accumulate`/`boost::algorithm` applies; manual string splitting where `boost::split` exists; custom option parsing where Boost.ProgramOptions exists |
| **Dependency misuse** | Calling OpenSSL EVP API directly when fc::ecc wraps it; using @noble/secp256k1 low-level when high-level API exists; manual AES-GCM when fc::aes_gcm exists |
| **Awkward patterns** | `if (x) return y; else return z;` where `return x ? y : z;` reads better; nested callbacks where coroutines/async apply; duplicated validation logic across evaluators |
| **Missing centralization** | Same constant defined in 3+ files; same helper function copied across modules; error messages hard-coded instead of centralized |
| **Over-engineering** | Template metaprogramming where a simple virtual function suffices; policy-based design for single-implementation cases; custom type-erasure where `std::variant`/`fc::static_variant` exists |
| **Under-engineering** | `std::string` for binary data; `int` for sizes/counts where `size_t`/`uint32_t` applies; raw pointers where `std::unique_ptr`/`shared_ptr` applies |
| **Inconsistent idioms** | Mixing `FC_ASSERT` and `assert`; mixing `fc::optional` and `std::optional`; mixing `fc::variant` and `std::variant` without justification |

## Rules (no exceptions)

1. **Prefer existing project dependencies first.** If fc, Boost, OpenSSL, @noble, or pyca/cryptography already provide it, use that — do not write your own.
2. **Centralize repeated logic.** If the same helper appears in 2+ files, extract to a shared utility (fc::crypto, fc::raw, or a new common header).
3. **Use the right abstraction level.** Call the highest-level API that expresses intent; drop to low-level only when necessary and document why.
4. **No duplicate constants.** Magic numbers, prefixes, tags, sizes — define once in a canonical location (e.g., `pq_types.hpp`, `bsip_*.hpp`).
5. **Consistent error handling.** Use `FC_ASSERT`/`FC_THROW` in core; use `Result<T, E>` or exceptions in JS/Python per project convention.
6. **Binary data is not `std::string`.** Use `std::vector<uint8_t>`, `fc::blob`, or `bytes` (JS) / `bytes` (Python).
7. **No TODO/FIXME in committed code.** Defer to `FIXME.md` with sessionID + timestamp per AGENTS.md.
8. **Prefer composition over inheritance.** Especially in consensus evaluators and protocol types.

## Checklist (every item, in order)

### 1. Reinvented Wheels

- [ ] No manual base58/base64/hex encoding where fc/Boost provides it
- [ ] No manual CBOR/varint/RLP where fc::raw provides it
- [ ] No custom hash (SHA-256/384/512, RIPEMD160) where fc::sha256 etc. exist
- [ ] No custom HMAC/KDF where fc::hmac/fc::kdf or OpenSSL EVP_KDF exist
- [ ] No custom AES-GCM/ChaCha20 where fc::aes_gcm or OpenSSL EVP exist
- [ ] No custom secp256k1 where fc::ecc or @noble/secp256k1 exist
- [ ] No custom ML-DSA/ML-KEM/SLH-DSA where fc PQ module provides it

### 2. Missing Standard Abstractions

- [ ] No raw loops where `std::transform`/`accumulate`/`copy_if`/`any_of`/`all_of` applies
- [ ] No manual string split/join/trim where `boost::algorithm` or `std::string_view` applies
- [ ] No manual option/config parsing where Boost.ProgramOptions or fc::json exists
- [ ] No manual file I/O where `boost::filesystem` or `fc::file` exists
- [ ] No manual threading where `boost::thread`/`fc::thread`/`std::thread` applies
- [ ] No manual time parsing where `fc::time_point`/`boost::posix_time` exists

### 3. Dependency Misuse

- [ ] OpenSSL EVP called directly only when fc wrapper is provably insufficient (document why)
- [ ] @noble/secp256k1 low-level API used only when high-level API cannot express the operation
- [ ] pyca/cryptography hazmat used only when high-level API cannot express the operation
- [ ] fc::ecc used for all secp256k1 operations in core (no raw libsecp256k1 calls)
- [ ] fc::raw::pack/unpack used for all wire serialization (no manual memcpy/endian)

### 4. Awkward Patterns

- [ ] No `if (cond) return a; else return b;` — use ternary or early return
- [ ] No nested callbacks > 2 levels where async/await or coroutines apply
- [ ] No duplicated validation logic across evaluators — centralize in a predicate
- [ ] No `switch` on enum where visitor pattern or `fc::static_variant::visit` applies
- [ ] No `dynamic_cast` in hot paths — use variant visitor or type tag
- [ ] No `std::bind` — use lambdas

### 5. Missing Centralization

- [ ] No constant defined in 2+ files (tags, sizes, prefixes, timeouts, limits)
- [ ] No helper function copied across 2+ modules — extract to shared utility
- [ ] No hard-coded error strings — use centralized error codes/messages
- [ ] No duplicate FC_REFLECT/FC_REFLECT_ENUM — verify generated once
- [ ] No duplicate BSIP constants — verify single source in `bsip_*.hpp` or `bsip-index.json`

### 6. Over-Engineering

- [ ] No template metaprogramming where virtual function or `std::variant` suffices
- [ ] No policy-based design for single-implementation cases
- [ ] No custom type-erasure where `fc::static_variant`/`std::variant` exists
- [ ] No CRTP where simple inheritance or composition applies
- [ ] No expression templates where simple loops read better

### 7. Under-Engineering

- [ ] No `std::string` for binary data — use `fc::blob`/`vector<uint8_t>`/`bytes`
- [ ] No `int`/`long` for sizes, counts, offsets — use `size_t`/`uint32_t`/`uint64_t`
- [ ] No raw pointers owning memory — use `std::unique_ptr`/`shared_ptr`/`fc::shared_ptr`
- [ ] No C arrays — use `std::array`/`std::vector`/`fc::array`
- [ ] No `void*` — use templates or `std::any`/`fc::variant`

### 8. Inconsistent Idioms

- [ ] Core: `FC_ASSERT`/`FC_THROW` only (no `assert`, no raw `throw`)
- [ ] Core: `fc::optional` preferred; `std::optional` only at ABI boundary
- [ ] Core: `fc::variant` for RPC/JSON; `fc::static_variant` for consensus types
- [ ] JS: `Result<T, E>` or exceptions per project convention; no naked `throw`
- [ ] Python: `raise` with custom exception types; no bare `except:`
- [ ] All: naming conventions followed (CamelCase types, snake_case functions/vars)

### 9. Cryptographic Code Specific

- [ ] No manual key derivation — use fc::kdf or spec-defined HKDF-SHA-384
- [ ] No manual nonce/IV generation — use fc::random or OpenSSL RAND
- [ ] No manual constant-time comparison — use `CRYPTO_memcmp` or fc::constant_time_eq
- [ ] No manual point validation — use fc::ecc or @noble built-in validation
- [ ] No manual signature encoding — use fc::ecc::compact_signature or variant codec
- [ ] All PQ operations route through fc PQ module (no direct OpenSSL/liboqs calls in consensus)

### 10. Test Code Quality

- [ ] No test-only duplication of production helpers — share via test fixtures
- [ ] No magic numbers in tests — use named constants from production code
- [ ] No `sleep`/timing flakiness — use deterministic clocks or mock time
- [ ] No test interdependence — each test runs in isolation

## Output

```json
{
  "skill": "code-elegance-audit",
  "auditor_model": "<exact model string — mandatory, AGENTS.md §11>",
  "round": <N>,
  "findings": [
    {
      "severity": "Critical|Important|Minor|Note",
      "checklist_item": "<item number>",
      "finding": "<description of hacky pattern>",
      "file:line": "<location>",
      "remediation": "<specific fix: use X instead of Y, extract to Z, centralize at W>",
      "dependency_available": "<name of existing dependency that should be used>"
    }
  ],
  "checklist": [
    { "item": "<N>", "status": "PASS|FAIL|SKIP", "evidence": "<file:line or reason>" }
  ],
  "baseline_commit": "<git rev-parse HEAD before>",
  "post_commit": "<git rev-parse HEAD after>",
  "timestamp": "<ISO 8601>"
}
```

Severity:
- `Critical` = Reinvented crypto primitive, missing constant-time comparison, raw pointer ownership in consensus, duplicate security-critical constants
- `Important` = Reinvented wheel (non-crypto), missing centralization (2+ files), awkward pattern in hot path, dependency misuse
- `Minor` = Under-engineering (wrong type), inconsistent idiom, over-engineering, test code quality
- `Note` = Style/readability only, no functional impact

## Red Flags — STOP and verify

- Any `memcpy`/`memset`/`memcmp` on cryptographic secrets
- Any `new`/`delete` in consensus code (libraries/chain, libraries/protocol)
- Any `std::string` holding private keys, signatures, or shared secrets
- Any direct OpenSSL/liboqs call in consensus paths (must route through fc)
- Any duplicate `FC_REFLECT` for the same type
- Any hard-coded tag/size/prefix in 2+ files
- Any `catch(...)` without rethrow in consensus code