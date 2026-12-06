# FIXME — Deferred / Out-of-Scope / Frontier Tasks

This file tracks issues, tasks, and decisions that are noticed but deferred,
out of scope for the current session, or genuinely beyond the current agent's
reliability (crypto frontier work). Any agent may add an item here at any
time. Items are checked off when resolved.

## How to Use FIXME.md

1. **Add an item whenever you notice something that can't be resolved now** —
   a link error, a missing dependency, a crypto primitive whose correctness you
   can't verify, a design question that needs a human decision, etc.
2. **Mark it with the sessionID and timestamp** when you add it:
   `FIXME-<sessionID>-<YYYYMMDD-HHMMSS>`.
3. **Check it off when resolved.** Do not delete unresolved items.
4. **Frontier-model bow-out:** If a task involves cryptographic primitives,
   zero-knowledge proofs, formal verification, or side-channel analysis that
   you are not certain you can perform correctly, add it here with a
   `FRONTIER` tag and bow out. Do not guess or implement crypto you cannot
   verify.

---

## Format

```
[ ] FIXME-<sessionID>-<YYYYMMDD-HHMMSS> <title>
    - Context: what was observed
    - Impact: what this blocks
    - Next step: what needs to happen to resolve
    - Tags: deferred|out-of-scope|frontier|needs-human
```

---

## Open Items

[ ] FIXME-ses-20261206-221000 OpenSSL 3.5 linking: undefined references to gss_delete_sec_context, ZSTD_* in witness_node link
    - Context: Bitshares-core links against system libssl 3.5 which transitively
      needs libgssapi_krb5, libzstd, libcom_err, libkeyutils. These are installed
      at /home/oracle/local/usr/lib/x86_64-linux-gnu but the linker may not
      resolve them through --sysroot path remapping.
    - Impact: AX-0 (witness_node build) cannot complete.
    - Next step: add -lzstd -lkrb5 -lgssapi_krb5 -lcom_err -lkeyutils to
      CMAKE_EXE_LINKER_FLAGS, or link against the local copies at
      /home/oracle/local/usr/lib/x86_64-linux-gnu.
    - Tags: deferred|build-blocker

[ ] FIXME-ses-20261206-221001 fc/CMakeLists.txt patched to build secp256k1-zkp + editline directly from source
    - Context: No autotools (autoreconf/aclocal) available in environment, so
      ExternalProject builds for secp256k1-zkp and editline fail. Patched
      CMakeLists.txt to compile sources directly instead.
    - Impact: Non-standard build path; needs review for correctness.
    - Next step: verify secp256k1-zkp and editline produce correct libraries
      when built directly.
    - Tags: deferred|build-workaround|needs-review

[ ] FIXME-ses-20261206-221002 CMake configure needs -DBoost_NO_BOOST_CMAKE=ON -DCMAKE_POLICY_VERSION_MINIMUM=3.5
    - Context: CMake 4.5.1 is newer than the project expects; custom FindBoost
      config conflicts with Boost 1.83 cmake packages; CMake < 3.10 compatibility
      removed from CMake 4.5.
    - Impact: Configure fails without these flags.
    - Next step: document these flags in REQUIREMENTS.md and CI.
    - Tags: deferred|build-config

[ ] FIXME-ses-20261206-221003 ML-DSA-87 / ML-KEM-1024 implementation (WP-C1)
    - Context: Core PQ cryptographic primitive implementation. Requires
      verifying NIST ACVP KATs on OpenSSL 3.5, AWS-LC, and liboqs backends.
    - Impact: WP-C1 is the next P0-Blocking work package after WP-C0.
    - Next step: Implement fc/crypto/mldsa.hpp, mlkem.hpp, slhdsa.hpp,
      hybrid.hpp with ACVP KATs and dudect constant-time checks.
    - Tags: frontier|p0-blocking|crypto

[ ] FIXME-ses-20261206-221004 Variant key/signature types (WP-C2, S-1/S-2)
    - Context: public_key_type and signature_type become fc::static_variants.
      JS serializer (operations.js) is auto-generated from core's
      js_operation_serializer; any core type change must be regenerated.
    - Impact: JS serializer must stay in sync with core protocol types.
    - Next step: Implement variant types in core, regenerate JS serializer,
      verify byte-identical serialization via WP-X3 interop matrix.
    - Tags: frontier|crypto|autogen

[ ] FIXME-ses-20261206-221005 PQ memo format + PQ1 registry (WP-C8, Section 5)
    - Context: ML-KEM-1024 + AES-256-GCM memo with HKDF-SHA-384 hybrid combiner.
      No-fork interim registry via custom_operation entries.
    - Impact: SNDL window for new memos stays open until this ships.
    - Next step: Implement memo variant, registry custom_operation, JS/Python
      clients, fingerprint display, witness-quorum countersignatures.
    - Tags: p0-blocking|crypto|consensus

[ ] FIXME-ses-20261206-221006 Confidential operations deprecation (WP-C5, BSIP-141)
    - Context: secp256k1-zkp Pedersen commitments / range proofs are
      quantum-vulnerable. Need governed exit window, unblind-to-PQ path.
    - Impact: Privacy feature removal requires stakeholder governance.
    - Next step: Draft BSIP-141, plan 12-month+ exit window, freeze
      secp256k1-zkp for historical replay only.
    - Tags: p0-parallel|governance|needs-human

[ ] FIXME-ses-20261206-221007 Gate G1 readiness criteria (Section 10.2)

[ ] FIXME-ses-20261206-221008 Build environment: linker cannot resolve zstd symbols
    - Context: Building witness_node fails with undefined references to
      ZSTD_initCStream, ZSTD_compressStream2, etc. from libcrypto.a. The
      local libzstd.a exists at /home/oracle/local/usr/lib/x86_64-linux-gnu/
      but the linker cannot resolve it due to --sysroot path remapping and
      link order issues. --sysroot is required for compilation (finds
      bits/wordsize.h, libc_nonshared.a) but breaks linker search paths.
    - Impact: AX-0 (witness_node build) cannot complete. Cannot verify
      WP-C0 toolchain or proceed to WP-C1 until build environment works.
    - Next step: Either (a) install build-essential via root/sudo, (b)
      fix linker path resolution so libzstd.a is found after libcrypto,
      or (c) build with shared libcrypto instead of static.
    - Tags: deferred|build-blocker|environment

[ ] FIXME-ses-20261206-221009 Gate G1 readiness criteria (Section 10.2)
    - Context: Fork activates on gates, not dates. Need 80% witness
      commitment, 2 explorers, exchange conformance, rollback rehearsal.
    - Impact: Mainnet activation cannot proceed without G1.
    - Next step: Define G1 checklist, track witness commitments, run testnet
      rehearsal (WP-X4).
    - Tags: governance|needs-human

---

## Frontier / Bow-Out Items

The following items are explicitly deferred because they require cryptographic
expertise beyond the current agent's reliable capability. Do not implement
without a frontier model or human expert review.

[ ] FIXME-ses-20261206-221006 ML-DSA-87 constant-time signing implementation
    - Context: FIPS 204 ML-DSA signing with hedged randomness. Side-channel
      resistance is critical; implementation errors can leak private keys.
    - Bow-out reason: Constant-time lattice-based signing requires specialized
      cryptographic implementation knowledge.
    - Next step: Use AWS-LC or OpenSSL 3.5 native ML-DSA if available; otherwise
      engage a frontier model or external auditor (Cure53/NCC/Trail of Bits).
    - Tags: frontier|crypto|side-channel|bow-out

[ ] FIXME-ses-20261206-221007 ML-KEM-1024 encapsulation/decapsulation
    - Context: FIPS 203 ML-KEM. Key encapsulation must be constant-time and
      correct; errors lead to key exposure or undecryptable memos.
    - Bow-out reason: Lattice-based KEM implementation requires specialized
      cryptographic knowledge.
    - Next step: Use AWS-LC or OpenSSL 3.5 native ML-KEM; verify with ACVP KATs.
    - Tags: frontier|crypto|bow-out

[ ] FIXME-ses-20261206-221008 SLH-DSA / stateful hash-based signatures
    - Context: FIPS 205 SLH-DSA is stateful; key state reuse is catastrophic.
      Must never be used for account keys; only release signing with HSM-backed
      one-time state.
    - Bow-out reason: Stateful signature security depends on correct state
      management; errors are catastrophic.
    - Next step: Restrict to agility registry only; HSM-backed release signing
      (WP-C7).
    - Tags: frontier|crypto|bow-out

---

## Resolved Items

(none yet)
