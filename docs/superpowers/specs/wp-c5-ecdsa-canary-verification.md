# Spec: C++/JS ECDSA Canary Verification (AD-18, BSIP-149)

## Problem
The Python SDK has working ECDSA canary verification (`pq_canary.py`), but C++ (cli_wallet) and JS SDK lack this capability. Per BSIP-149 and the BTS-PQ-1-A3 Repair Specification, all three implementations must verify the published ECDSA canary signature to detect classical crypto compromise and justify the `pq_emergency_sunset` path.

## Background
- **BSIP-149** defines the ECDSA canary mechanism:
  - Published seed: `BTS-PQ-1 Canary Seed: 2026-12-08`
  - Published message: `BTS-PQ-1 ECDSA Canary: The classical curve is broken`
  - Published public key (base58): `BTS3L2RPzdkr9jwGSDMUxn9f1hhbmWA7uHunURgdgn9GNMmJAgpEkS`
  - Published signature (hex): `75dd91b7e86828f804519c8651fb2fe722c31ce961836a29e6593074c751e5de1728baa22881c8a822144d7bb0e56f904c24ec3f49d3de1a4a9a3b49829da14e`
  - Verification: SHA-256(seed) → deterministic secp256k1 keygen (RFC 6979) → sign(message) → compare signatures

- **Python implementation** (`/workspace/tooling/pq_canary.py`): ✅ Working
- **C++ implementation** (`wallet_api::verify_ecdsa_canary()`): ✅ Implemented in wallet_sign.cpp, built successfully
- **JS implementation**: ❌ Missing

## Strategic Vision Alignment
Per BTS-PQ-1 Base Specification and CNSA 2.0:
- Classical secp256k1 is treated as untrusted (NSA PP-26-4956, NIST IR 8547)
- Canary provides cryptographic proof of classical curve compromise
- Failure triggers `pq_emergency_sunset` one-way latch (governance invariant)
- All client implementations must have canary verification for consistent network response

## Requirements

### Must Have
1. **JS SDK canary verification** in `bitshares-js/lib/ecc/src/pq_canary.js` (or similar location)
2. **CLI access** in `cli_wallet` for C++ verification (already has `verify_ecdsa_canary` RPC)
3. **Consistent behavior** across all three implementations:
   - Returns `true` if secp256k1 canary verifies (classical crypto holds)
   - Returns `false` if canary verification failed (classical crypto compromised)
4. **Unit tests** for all three implementations using the published vectors

### Nice to Have
- Integration with wallet UI to show canary status
- Automatic periodic canary check in background

## Technical Approach

### JS Implementation
Create `/workspace/repos/bitshares-js/lib/ecc/src/pq_canary.js`:
```javascript
import { PrivateKey, PublicKey, Signature } from "./index";
import { sha256 } from "./hash";

const CANARY_SEED = "BTS-PQ-1 Canary Seed: 2026-12-08";
const CANARY_MESSAGE = "BTS-PQ-1 ECDSA Canary: The classical curve is broken";
const CANARY_PUBLIC_KEY_B58 = "BTS3L2RPzdkr9jwGSDMUxn9f1hhbmWA7uHunURgdgn9GNMmJAgpEkS";
const CANARY_SIGNATURE_HEX = "75dd91b7e86828f804519c8651fb2fe722c31ce961836a29e6593074c751e5de1728baa22881c8a822144d7bb0e56f904c24ec3f49d3de1a4a9a3b49829da14e";

export function verifyEcdsaCanary() {
    // 1. Derive seed hash from CANARY_SEED
    const seedHash = sha256.hash(CANARY_SEED);
    
    // 2. Regenerate private key from seed hash (deterministic RFC 6979)
    const privateKey = PrivateKey.fromSeed(seedHash);
    
    // 3. Derive public key
    const publicKey = privateKey.toPublicKey();
    
    // 4. Verify against published base58 public key
    const expectedPublicKey = PublicKey.fromString(CANARY_PUBLIC_KEY_B58);
    if (!publicKey.equals(expectedPublicKey)) {
        return false;
    }
    
    // 5. Sign the message deterministically (RFC 6979)
    const messageHash = sha256.hash(CANARY_MESSAGE);
    const signature = privateKey.sign(messageHash);
    
    // 6. Compare with published signature
    const computedSigHex = signature.toHex();
    return computedSigHex === CANARY_SIGNATURE_HEX;
}
```

### C++ Implementation (Already Done)
- `wallet_api_impl::verify_ecdsa_canary()` in `wallet_sign.cpp`
- Exposed via `wallet_api::verify_ecdsa_canary()` RPC
- Built successfully with witness_node

### Testing
1. Unit test in JS: `test/ecc/pq_canary.test.js`
2. Unit test in C++: Add to `chain_test` or `wallet_test`
3. Cross-repo verification: All three return `true` with current published vectors

## Acceptance Criteria
1. ✅ C++ `verify_ecdsa_canary()` compiles and links (done)
2. ❌ JS `verifyEcdsaCanary()` implemented and exported
3. ❌ JS unit test passes with published vectors
4. ❌ C++ unit test passes (can be RPC test via cli_wallet)
5. ❌ Python, C++, JS all return `true` for current canary
6. ❌ Cross-repo consistency verified

## Files to Create/Modify
- `/workspace/repos/bitshares-js/lib/ecc/src/pq_canary.js` (new)
- `/workspace/repos/bitshares-js/lib/ecc/src/index.js` (export)
- `/workspace/repos/bitshares-js/test/ecc/pq_canary.test.js` (new)
- `/workspace/repos/bitshares-core/libraries/wallet/wallet_test.cpp` (add test, if needed)

## Dependencies
- JS: `@noble/secp256k1` for deterministic signing (RFC 6979)
- JS: Existing `sha256` hash implementation
- C++: `fc::ecc::private_key::regenerate()` for deterministic keygen

## Risk Assessment
- **Low**: Deterministic algorithms (RFC 6979, SHA-256) are well-defined
- **Low**: Published vectors are immutable reference
- **Medium**: JS `@noble/secp256k1` must support deterministic signing from seed

## Timeline
- **Day 1**: Implement JS canary verification
- **Day 2**: Write JS unit tests, verify cross-repo consistency
- **Day 3**: Add C++ unit test, verify all three implementations match

## Next Steps
1. Implement JS `pq_canary.js` using `@noble/secp256k1`
2. Export from `lib/ecc/src/index.js`
3. Write unit test with published vectors
4. Run JS test suite
5. Verify C++ cli_wallet RPC returns `true`
6. Verify Python `pq_canary.py` returns `true`
7. Document in BSIP-149 compliance checklist