# WP-J3 (js/pq3-registry-client) design — bitshares-js registry client + wallet v2

## Intent and why
WP-J3 adds the client-side half of the no-fork PQ key registry (BSIP-140 / WP-C8): a registry client that reads/writes PQ memo key entries on-chain, fingerprint display for out-of-band verification, and wallet v2 (Argon2id + AES-256-GCM over IndexedDB) with legacy v1 import. This lets upgraded wallets discover recipient PQ memo keys and store PQ keys securely, closing the SNDL memo window client-side before the hard fork. Mirrors python-bitshares WP-P1 wallet v2 and BSIP-140 registry format.

## Goals / non-goals / anti-goals
- Goals: registry read/write (account -> PQ memo key BTSKEM + fingerprint), fingerprint display UI data, wallet v2 create/unlock/lock/add_key/get_private_key/save/load, v1 import, Argon2id floor (64 MiB, t=3, p=1), AX-J3 tests.
- Non-goals: running a live node (tests use fixtures/mocks), the on-chain core indexer (WP-C8), the PQ memo format itself (WP-J2 done).
- Anti-goals: diverging from Python wallet v2 file format (JSON version 2, argon2id, AES-256-GCM, salt/nonce/ct/tag hex), using @noble/post-quantum for high-value signing (policy from WP-J2).

## Constraints
- Python wallet v2 file format is the interop reference: JSON `{version:2, kdf:"argon2id", kdf_params:{memory_cost,time_cost,parallelism,length}, salt, master_key:{nonce,ct,tag}, keys:{pubkey:{nonce,ct,tag}}}`; memory_cost >= 65536 KiB (64 MiB), time_cost=3, parallelism=1, length=32.
- BSIP-140 registry entry: custom_operation {account, pq_memo_key (variant/BTSKEM), fingerprint, witness_quorum?}, signed by active key.
- Argon2id in Node needs an npm package; native `argon2` needs a compiler (build is blocked), so prefer `argon2-browser` (pure JS WASM) with a Node fallback path.
- IndexedDB is browser-only; Node tests use an in-memory store exposing the same get/set interface.

## Approach (one sensible way)
1. `lib/ecc/src/argon2id.js` — Argon2id KDF wrapper (argon2-browser), derive_wallet_key(password, salt, params) -> 32-byte KEK, new_salt() -> 16 bytes. Enforces floor (>=64 MiB, t=3, p=1).
2. `lib/wallet/WalletV2.js` — class mirroring Python WalletV2: create/unlock/lock/add_key/get_private_key/get_public_keys/save/load/import_v1. AES-256-GCM via Node crypto. Storage adapter: IndexedDB in browser, in-memory/JSON in Node.
3. `lib/chain/registry-client.js` — read/write PQ memo key registry entries as custom_operations against the chain API (account -> {pq_memo_key, fingerprint}); fingerprint string for OOB verification.
4. Wire exports into lib/ecc/index.js, lib/index.js, lib/index.d.ts.
5. Tests: test/wallet/WalletV2.js (round-trip, wrong passphrase, locked, file format, v1 import), test/chain/RegistryClient.js (encode/decode registry op, fingerprint), AX-J3 KATs + round-trip + floor enforcement.

Parts left to the builder: exact argon2-browser API shape (verify at install time); IndexedDB adapter shim choice for Node tests.
