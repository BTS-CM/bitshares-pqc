# Implementation Plan: C++/JS ECDSA Canary Verification (AD-18)

## Objective
Implement ECDSA canary verification in JS SDK to match existing C++ and Python implementations, achieving cross-repo consistency per BSIP-149.

## Current State
- ✅ Python: `/workspace/tooling/pq_canary.py` — working, returns `true`
- ✅ C++: `wallet_api_impl::verify_ecdsa_canary()` in `wallet_sign.cpp` — implemented, builds
- ❌ JS: Missing implementation in `bitshares-js/lib/ecc/`

## Task Breakdown

### Task 1: Implement JS Canary Verification (Day 1)
**File**: `/workspace/repos/bitshares-js/lib/ecc/src/pq_canary.js`

**Steps**:
1. Create `pq_canary.js` with `verifyEcdsaCanary()` function
2. Use `@noble/secp256k1` for deterministic RFC 6979 signing
3. Use existing `sha256` from `./hash.js`
4. Export the function

**Implementation Details**:
```javascript
// pq_canary.js
import { sha256 } from "./hash";
import { secp256k1 } from "@noble/secp256k1";
import { bytesToHex, hexToBytes } from "@noble/hashes/utils";

const CANARY_SEED = "BTS-PQ-1 Canary Seed: 2026-12-08";
const CANARY_MESSAGE = "BTS-PQ-1 ECDSA Canary: The classical curve is broken";
const CANARY_PUBLIC_KEY_B58 = "BTS3L2RPzdkr9jwGSDMUxn9f1hhbmWA7uHunURgdgn9GNMmJAgpEkS";
const CANARY_SIGNATURE_HEX = "75dd91b7e86828f804519c8651fb2fe722c31ce961836a29e6593074c751e5de1728baa22881c8a822144d7bb0e56f904c24ec3f49d3de1a4a9a3b49829da14e";

// Base58 decode (reuse existing PublicKey logic)
function decodeBase58PublicKey(b58) {
    // Reuse existing PublicKey.fromString logic
    const { PublicKey } = require("."); // or import
    return PublicKey.fromString(b58);
}

export function verifyEcdsaCanary() {
    // 1. SHA-256 of seed
    const seedHash = sha256.hash(CANARY_SEED);
    
    // 2. Deterministic private key from seed (RFC 6979)
    // @noble/secp256k1 uses RFC 6979 by default for signing
    // For keygen from seed, we use the seed directly as private key
    const privateKey = secp256k1.utils.bytesToHex(seedHash); // 32 bytes
    
    // 3. Derive public key
    const publicKey = secp256k1.getPublicKey(privateKey, false); // uncompressed
    
    // 4. Verify against published public key
    const expectedPk = decodeBase58PublicKey(CANARY_PUBLIC_KEY_B58);
    // Compare public keys (need to handle format differences)
    
    // 5. Sign message deterministically
    const messageHash = sha256.hash(CANARY_MESSAGE);
    const signature = secp256k1.sign(messageHash, privateKey, { 
        canonical: true,
        der: false // compact format
    });
    
    // 6. Compare signatures
    const computedSigHex = bytesToHex(signature);
    return computedSigHex === CANARY_SIGNATURE_HEX;
}
```

**Note**: Need to verify `@noble/secp256k1` API for deterministic keygen from seed. The library's `getPublicKey` takes a private key (32 bytes). The seed hash IS the private key for deterministic generation.

### Task 2: Export from Index (Day 1)
**File**: `/workspace/repos/bitshares-js/lib/ecc/src/index.js`

Add export:
```javascript
export { verifyEcdsaCanary } from "./pq_canary";
```

### Task 3: Write Unit Tests (Day 2)
**File**: `/workspace/repos/bitshares-js/test/ecc/pq_canary.test.js`

```javascript
import { describe, it } from "mocha";
import { assert } from "chai";
import { verifyEcdsaCanary } from "../../lib/ecc/src/pq_canary";

describe("ECDSA Canary Verification (BSIP-149)", () => {
    it("should verify published canary signature", () => {
        const result = verifyEcdsaCanary();
        assert.strictEqual(result, true, "Canary verification should pass with current published vectors");
    });
});
```

### Task 4: Verify Cross-Repo Consistency (Day 2-3)
**Commands**:
```bash
# Python
cd /workspace && python tooling/pq_canary.py

# C++ (via cli_wallet RPC)
cd /workspace/repos/bitshares-core && ./build/programs/cli_wallet/cli_wallet --help | grep canary
# Then run cli_wallet and call verify_ecdsa_canary

# JS
cd /workspace/repos/bitshares-js && BABEL_ENV=test npx mocha --require @babel/register ./test/ecc/pq_canary.test.js
```

All three must return `true`.

### Task 5: Add C++ Unit Test (Day 3)
**File**: `/workspace/repos/bitshares-core/libraries/wallet/wallet_test.cpp`

Add test case calling `wallet_api_impl::verify_ecdsa_canary()` and asserting `true`.

## Verification Commands

```bash
# 1. JS test
cd /workspace/repos/bitshares-js && BABEL_ENV=test NODE_OPTIONS=--no-experimental-detect-module npx mocha --require @babel/register ./test/ecc/pq_canary.test.js

# 2. Python test
cd /workspace && python tooling/pq_canary.py

# 3. C++ test (after building)
cd /workspace/repos/bitshares-core && GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./build/tests/wallet_test --run_test=ecdsa_canary_test
```

## Acceptance Criteria
- [ ] JS `verifyEcdsaCanary()` implemented in `lib/ecc/src/pq_canary.js`
- [ ] JS exports from `lib/ecc/src/index.js`
- [ ] JS unit test passes
- [ ] Python, C++, JS all return `true` for current canary vectors
- [ ] Cross-repo consistency documented

## Dependencies
- `@noble/secp256k1` already in bitshares-js dependencies
- Existing `sha256` hash in `lib/ecc/src/hash.js`
- Existing `PublicKey` base58 decoding in `lib/ecc/src/index.js`

## Risk Mitigation
- If `@noble/secp256k1` doesn't support direct seed→keygen, use `secp256k1.utils.hmacSha256` for RFC 6979 key derivation
- Fallback: Port Python's deterministic keygen logic exactly

## Notes
- This is AD-18 from the audit findings (Critical)
- BSIP-149 compliance required for Gate G1
- Canary verification is the trigger for `pq_emergency_sunset` governance invariant