---
name: deliverable-alignment-audit
description: >
  Use when auditing alignment between BTS-PQ-1 deliverables (Spec v2.0,
  BSIPs 137-153, whitepaper, lightpaper, pitchdeck) and actual code across
  all four repos (bitshares-core/fc, bitshares-js, python-bitshares). Every
  deliverable section is traced to a code location; every code PQ type/tag/
  size/envelope/layout is traced back to a normative spec or BSIP section.
  Triggers: reviewing docs/deliverable/ against repos/bitshares-core,
  repos/bitshares-js, repos/python-bitshares.
version: 1.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# Deliverable-to-Code Alignment Audit (BTS-PQ-1-A3 Aligned)

## Overview

This skill audits cross-cutting consistency between the normative deliverables
(Spec Version 2.0, BSIPs 137-153, audience papers) and the implementation code
across C++, JS, and Python. The goal is to catch three failure modes:

1. **Spec → Code mismatch:** A spec section describes behavior that code does
   not implement (or implements differently).
2. **Code → Spec mismatch:** Code implements PQ behavior that no spec or BSIP
   authorizes (unreviewed crypto decisions).
3. **Deliverable → Deliverable mismatch:** Two documents disagree on tags,
   sizes, layout, checksums, domain strings, or recovery policy.

This skill aligns with **Spec Sections 3.2 (S-1/S-2), 4 (all), 5 (S-5), 6,
13 (Library Contracts)** and **Appendices A, F**. It covers acceptance gates
**AX-R2, AX-R3, AX-R7, AX-R8, AX-R9, AX-R10, AX-R11, AX-R13, AX-R14, AX-R17,
AX-R21, AX-R22, AX-RJ, AX-RP, AX-RD**.

## When to Use

- Reviewing docs/deliverable/BitShares_PQC_Build_Specification_Version_2.0.md
  against repos/bitshares-core/libraries/protocol and libraries/fc
- Reviewing BSIPs 137-153 against code in all three repos
- Reviewing whitepaper/lightpaper/pitchdeck claims against code behavior
- Checking tag tables (Appendix F.3) match C++/JS/Python variant tags
- Checking domain separation strings (Appendix F.4) match all implementations
- Checking size tables (Appendix F.2) match actual wire sizes

Do NOT use for: primitive-level crypto audits (pqc-crypto-primitive-audit),
variant-type-only audits (pqc-protocol-variant-audit), wallet KDF
(pqc-wallet-v2-audit), P2P handshake (pqc-p2p-transport-audit), or BSIP
structure/index review (bsip-readiness-review).

## Rules (no exceptions)

1. **Every spec tag must match code.** Appendix F.3 tag values for
   pq_public_key_type (0=ML-DSA-87, 1=ML-DSA-65, 2=SLH-DSA, 3=commitment)
   must match C++ pq_public_key_type, Python variants.py KEY_TYPE_*, and JS
   public_key_variant tags. Any mismatch is Critical.

2. **Every spec size must match code.** Appendix F.2 sizes (2592, 4627,
   1568, 4692, 33, 65) must match C++ pq_key.hpp/pq_signature.hpp exact-size
   checks, Python KEY_TYPE_SIZES, and JS static_variant entries. Any mismatch
   is Critical.

3. **Every spec domain string must match code.** Appendix F.4 strings
   (BTS-PQ-HYBRID/v1, BTS-PQ-BLOCK/v1, BTS-PQ-P2P/v1, etc.) must appear
   verbatim in C++, Python, and JS implementations. Any missing or different
   string is Critical for cross-repo interop.

4. **Every checksum algorithm must match code.** Spec says SHA-384-truncated
   checksums for PQ base58. C++ pq_key.cpp using SHA-512 is a mismatch.
   Any mismatch is Critical.

5. **Every domain separation string must be documented.** Appendix F.4 must
   list every string used in code (including Python memo context string).
   Any undocumented string is Important.

6. **Every BSIP must be consistent with Spec v2.0.** If Spec v2.0 and BSIP-137
   disagree on whether public_key_type becomes a variant, Spec v2.0 wins
   (merged spec is normative). Any BSIP contradicting Spec v2.0 is Critical.

7. **Recovery policy must not use classical proof of possession.** Spec §4.11
   explicitly forbids classical proof-of-possession recovery. Any BSIP or code
   describing legacy-signed recovery is Critical.

8. **No hard-coded sizes in consensus code.** All key/signature lengths derive
   from variant registry tags. Magic constants 2592, 4627, 1568, 4692 in
   consensus logic (not exact-size codec assertions) are Important.

## Checklist (every item, in order)

### Tag Table Consistency (Appendix F.3)

1. **C++ pq_public_key_type tags match spec.** C++ types.hpp:195-210:
   tag 0=ML-DSA-87, 1=ML-DSA-65, 2=SLH-DSA, 3=SHA-256 commitment matches
   Spec Appendix F.3.
   **Plan Task 1.3**

2. **Python variants.py tags match C++.** Python
   bitsharesbase/pq/variants.py:28-32: KEY_TYPE_LEGACY_SECP256K1=0,
   KEY_TYPE_MLDSA_87=1, KEY_TYPE_MLDSA_65=2, KEY_TYPE_SLH_DSA=3,
   KEY_TYPE_SHA256_COMMITMENT=4 must NOT be used for pq_public_key_type
   (which is PQ-only, no legacy). Mismatch with C++ tag 0=ML-DSA-87 is
   Critical.
   **Plan Task 1.3, 4.2**

3. **JS public_key_variant tags match C++.** JS
   bitshares-js/lib/serializer/src/types.js:1022-1023: tags 0-4 with
   legacy=0 must NOT be used for PQ key variant. Mismatch with C++ is
   Critical.
   **Plan Task 1.3, 4.1**

### Size Table Consistency (Appendix F.2)

4. **C++ exact-size checks match spec.** C++ pq_key.hpp expected sizes for
   tags 0/1/2/3 match 2592/1952/32-or-64/32 bytes respectively.
   **Plan Task 1.1**

5. **C++ pq_signature expected sizes match spec.** C++
   pq_authorization.cpp:expected_sig_size() returns 4627/3309/7856/4692 for
   tags 0/1/2/3 respectively. SLH-DSA-256s (29792) missing is Critical.
   **Plan Task 1.4**

6. **Python KEY_TYPE_SIZES match spec.** Python variants.py:40-45 sizes match
   33/2592/1952/32. Missing SLH-DSA-256s (29792 signature) is Important.
   **Plan Task 1.1, 4.2**

7. **JS static_variant sizes match spec.** JS types.js:1015-1037 entries match
   C++ exact sizes.
   **Plan Task 1.1, 4.1**

### Domain Separation Strings (Appendix F.4)

8. **All F.4 strings exist in code.** BTS-PQ-HYBRID/v1,
   BTS-PQ-BLOCK/v1, BTS-PQ-P2P/v1, BTS-PQ-LIGHT/v1/, BTS-PQ-HIGH/v1/,
   BTSMLD, BTSKEM appear verbatim in C++, Python, JS.
   **Plan Task 1.1, 3.2, 7.2**

9. **Memo context string documented.** Python memo.py:51-61 context
   string `b"BTS-PQ-memo-v1"` + hybrid/pq suffix is added to Appendix F.4.
   C++ pq_memo.cpp uses same string.
   **Plan Task 3.1, 4.2**

### Checksum Algorithm Consistency

10. **PQ base58 checksum is SHA-384-truncated.** C++ pq_key.cpp:17 uses
    fc::sha384::hash (not SHA-512) truncated to 4 bytes. Python variants.py
    _checksum uses SHA-384 for PQ types.
    **Plan Task 1.3, 4.2**

11. **Hybrid leg digest hash algorithm documented.** Spec Appendix F.4
    documents whether hybrid leg digest uses SHA-256 or SHA-384. C++
    pq_authorization.cpp:81-96 uses SHA-256; Python/JS must match.
    **Plan Task 2.2, 4.1, 4.2**

### BSIP → Spec Consistency

11. **BSIP-137 matches Spec v2.0 §3.2 S-1/S-2.** public_key_type stays
    legacy 33-byte (not variant); pq_public_key_type is separate PQ type.
    BSIP-137 rewritten if it says otherwise.
    **Plan Task 1.3**

12. **BSIP-139 matches Spec v2.0 §5.2.** memo_data keeps legacy fields and
    appends pq_ciphertext as gated field (not a variant-wrapped structure).
    **Plan Task 3.1**

13. **BSIP-144 matches Spec v2.0 §4.11.** Recovery does NOT rest on classical
    proof of possession. Recovery uses PQ-bound mechanisms only.
    **Plan Task 3.4, 15**

14. **BSIP-145 matches code.** state_anchor is fc::pq_gated<fc::sha256> (no
    state_anchor_ext struct with block_num/timestamp).
    **Plan Task 3.3**

15. **Duplicate BSIP-149 files consolidated.** Only one BSIP-149 remains;
    duplicate removed or archived.
    **Plan Task 4.4**

### Whitepaper / Lightpaper / Pitchdeck Consistency

16. **Whitepaper code patterns match actual code.** pq_gated usage,
    key_ref envelope, hybrid signature layout [65][4627], activation latch,
    all match C++ implementation.
    **Plan Task 4.1**

17. **Lightpaper rejected-options table matches Spec §12.** Every rejected
    position in the lightpaper has a corresponding entry in Spec Appendix S.
    **Plan Task 4.2**

18. **Pitchdeck integration table matches API contracts.** getProtectionStatus,
    getSchemeStatus, getAnchorStatus, getRequiredSignaturesPQ, etc. match
    Spec §13.1.
    **Plan Task 4.4**

## Output

```json
{"skill":"deliverable-alignment-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"DA-01","severity":"Critical|Important|Minor","check":"tag-table|size-table|domain-strings|checksum-alg|bsip-vs-spec|recovery-policy|no-hard-coded-sizes|whitepaper-vs-code|lightpaper-vs-spec|pitchdeck-vs-api","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["deliverables not reviewed"]}
```

Severity: `Critical` = tag/size mismatch between repos, spec vs BSIP
contradiction, undocumented domain string, classical proof-of-possession
recovery, missing key_id() implementation. `Important` = missing SLH-DSA-256s
size, SHA-512 vs SHA-384 checksum, hybrid digest hash mismatch, undocumented
BSIP contradiction, missing document cross-reference. `Minor`/`Note` =
doc delta, duplicate file, outdated comment.

## Red Flags — STOP and verify

- Tag 0 means different things in C++ vs Python vs JS.
- Spec Appendix F.3 and Python variants.py disagree on tag→algorithm mapping.
- BSIP-137 says public_key_type is a variant; Spec v2.0 says it isn't.
- BSIP-144 describes legacy-signed recovery; Spec §4.11 forbids it.
- Python memo context string not in Appendix F.4.
- No key_id() implementation for pq_public_key_type.
- Duplicate BSIP-149 files with different content.