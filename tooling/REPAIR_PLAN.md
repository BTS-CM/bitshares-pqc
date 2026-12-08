# BTS-PQ-1 Repair Execution Plan

This document specifies the execution plan for repairing all Critical and
Important findings from audit rounds 2, 3, and 4, as documented in
tooling/REPAIRS.md.

## Overview

The BTS-PQ-1 hard fork build has all P0-Blocking core code complete and
compiling. Remaining work consists of:

1. **Code fixes** (PQ-08 through PV-06, JS-05 through PY-09, MQ-03 through MQ-13,
   WV-05 through WV-10, RS-01 through RS-15)
2. **Audit completion** (pqc-js-sdk-audit subagent, external audit)
3. **Testnet rehearsal** (AX-3)
4. **Gate G1 readiness** (80% witness commitment, explorers, exchange conformance)

## Execution Order

Repairs must be executed in dependency order:

### Phase 1: Critical Code Fixes (Immediate)

These repairs fix security vulnerabilities and compilation issues that must
be resolved before any release:

| # | Skill | Finding | Action | Est. Time |
|---|-------|---------|--------|-----------|
| 1 | pqc-crypto-primitive | PQ-10: std::rand() → RAND_bytes() | Done | - |
| 2 | pqc-protocol-variant | PV-06: HTTL sha1/ripemd160 rejection | Done | - |
| 3 | pqc-crypto-primitive | PQ-08: dudect constant-time tests | ~2 hours |
| 4 | pqc-crypto-primitive | PQ-09: Export golden fixtures | Done | - |
| 5 | pqc-wallet-v2 | WV-05: Weak password rejection | Done | - |
| 6 | pqc-memo-registry | MQ-03: Pure ss_pq after sunset switch | ~4 hours |
| 7 | pqc-memo-registry | MQ-10: Prune-and-re-attest | ~4 hours |
| 8 | pqc-memo-registry | MQ-11: Registry retirement at sunset | ~4 hours |
| 9 | pqc-memo-registry | MQ-13: SNDL advisory | Done | - |
| 10 | pqc-cbom-inventory | CB-05: SNDL advisory | Done | - |
| 11 | pqc-cbom-inventory | CB-04: Six-action checklist completion | ~4 hours |

### Phase 2: Client Library Fixes (Days 2-4)

| # | Skill | Finding | Action | Est. Time |
|---|-------|---------|--------|-----------|
| 12 | pqc-js-sdk | JS-05: WASM liboqs signing | ~8 hours |
| 13 | pqc-js-sdk | JS-06: Independent audit | Blocked until Dec 13 |
| 14 | pqc-python-sdk | PY-08: PyPI trusted publishing | ~4 hours |
| 15 | pqc-python-sdk | PY-09: Exchange conformance | ~16 hours |
| 16 | pqc-js-sdk | JS-08: Interop matrix evidence | ~4 hours |

### Phase 3: Release Supply Chain (Days 5-7)

| # | Skill | Finding | Action | Est. Time |
|---|-------|---------|--------|-----------|
| 17 | pqc-release-supply | RS-01: Dual LMS+ML-DSA signing | ~16 hours |
| 18 | pqc-release-supply | RS-02: HSM-backed LMS key mgmt | ~8 hours |
| 19 | pqc-release-supply | RS-03: GPG key rotation | ~4 hours |
| 20 | pqc-release-supply | RS-04: Gitian reproducible builds | ~8 hours |
| 21 | pqc-release-supply | RS-07: PyPI trusted publishing | ~4 hours |
| 22 | pqc-release-supply | RS-08: TLS 1.3 only on endpoints | ~2 hours |
| 23 | pqc-release-supply | RS-10: P-384 interim certs | ~4 hours |
| 24 | pqc-release-supply | RS-11: MTC migration path | ~2 hours |
| 25 | pqc-release-supply | RS-14: ACVP vectors in CI | ~8 hours |
| 26 | pqc-release-supply | RS-15: Vendor PQC readiness | ~4 hours |

### Phase 4: Interop Matrix (Days 8-9)

| # | Skill | Finding | Action | Est. Time |
|---|-------|---------|--------|-----------|
| 27 | pqc-interop-matrix | IM-03: Wire fc tests to golden fixtures | ~4 hours |
| 28 | pqc-interop-matrix | IM-04: Wire JS serializer to golden fixtures | ~4 hours |
| 29 | pqc-interop-matrix | IM-05: Wire Python tests to golden fixtures | ~4 hours |
| 30 | pqc-interop-matrix | IM-06: BouncyCastle reference | ~8 hours |
| 31 | pqc-interop-matrix | IM-09: Drift detection protocol | ~8 hours |
| 32 | pqc-interop-matrix | IM-02: CI interop matrix job | ~16 hours |

### Phase 5: Testnet Rehearsal (Days 11-14)

| # | Skill | Finding | Action | Est. Time |
|---|-------|---------|--------|-----------|
| 33 | replay-soak-audit | AX-3: Testnet rehearsal | ~4 days |
| 34 | pqc-js-sdk-audit | Independent audit completion | Blocked until Dec 13 |

---

## Dependency Graph

```
PQ-10 (std::rand fix) ──┐
PV-06 (HTLC variant)   │
PQ-09 (golden fixtures) ──┐
WV-05 (weak password)   │
MQ-03 (pure ss_pq) ─────┼──→ Phase 1 Complete
MQ-10 (prune-reattest)  │
MQ-11 (registry retire) │
MQ-13 (SNDL advisory)   │

JS-05 (WASM liboqs) ────┐
JS-06 (audit subagent) ─┼──→ Phase 2 Complete (blocked until Dec 13)
PY-08 (PyPI attest) ───┘
PY-09 (exchange conf) ───┘
JS-08 (interop fixtures)─┘

RS-01 (dual signing) ────┐
RS-02 (LMS key mgmt) ───┼──→ Phase 3 Complete
RS-03 (GPG rotation) ──┤
RS-04 (Gitian) ───────┤
RS-07 (PyPI attest) ──┤
RS-08 (TLS 1.3) ──────┤
RS-10 (P-384 certs) ──┤
RS-11 (MTC path) ─────┤
RS-14 (ACVP CI) ──────┤
RS-15 (vendor ready) ──┘

IM-03 (core fixtures) ──┐
IM-04 (JS fixtures) ───┼──→ Phase 4 Complete
IM-05 (Py fixtures) ───┤
IM-06 (BouncyCastle) ──┤
IM-09 (drift detect) ──┘
IM-02 (CI job) ────────┘
```

## Resource Estimate

| Phase | Duration | Resources Needed |
|-------|----------|------------------|
| Phase 1 | 2 days | 1 developer |
| Phase 2 | 4 days | 1 developer + audit subagent quota |
| Phase 3 | 5 days | 1 developer + HSM access |
| Phase 4 | 4 days | 1 developer + BouncyCastle impl |
| Phase 5 | 4 days | Testnet access + witnesses |

**Total estimated effort: ~21 developer days**

## Risk Assessment

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Audit subagent quota exhausted | High | Blocks JS ship gate | Re-dispatch after Dec 13; obtain paid model approval |
| External audit funding unavailable | High | Blocks JS/Python ship gates | Seek grant funding; use internal audits |
| Testnet access unavailable | Medium | Blocks AX-3 rehearsal | Set up local testnet with multiple witnesses |
| WASM liboqs build failure | Medium | Blocks JS high-value signing | Fall back to @noble/secp256k1 with warning |
| ACVP vectors unavailable | Medium | Blocks AWS-LC backend verification | Use OpenSSL 3.5 native KATs only |

## Success Criteria

All repairs are complete when:

1. All audit JSON files show `gate: "GO"` (not GO_WITH_CONDITIONS or NO_GO)
2. All Critical findings have `verdict: "PASS"`
3. All Important findings have `verdict: "PASS"` or `verdict: "QUALIFIED"` with documented justification
4. `witness_node` builds and links without errors
5. All 69+ Python PQ tests pass
6. All 43+ JS PQ tests pass
7. Interop matrix CI job runs and passes on all six backends
8. Testnet rehearsal passes with 90% witness participation

---

## Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-12-08 | Build Agent | Initial repair specification |
