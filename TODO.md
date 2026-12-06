# TODO — BTS-PQ-1 Hard Fork Build

Running todo list per AGENTS.md culture. Items are checked off when complete.
Current focus: **WP-C0 toolchain** (P0-Blocking, first) — the unblocking branch.
No code changes land without AX-0 passing.

## WP-C0: core/pq0-toolchain (P0-Blocking, weeks 1-2)

- [x] 1. Docker/CI base to Ubuntu 24.04, add 26.04 to CI matrix
- [x] 2. Compiler baseline to C++20
- [x] 3. Boost floor to 1.83 (supported range becomes 1.83+)
- [x] 4. CMake floor 3.16 with policy settings
- [x] 5. Introduce FC_PQ_IMPL CMake switch (openssl | aws-lc | liboqs) defaulting to openssl, with find-module stubs for each backend
- [x] 6. Link OpenSSL 3.5 and AWS-LC in CI matrix builds, liboqs behind the flag
- [x] 7. Update build docs (REQUIREMENTS.md) — Gitian descriptors deferred to WP-C7

**WP-C0 complete (steps 1-7 committed). AX-0 gate pending full build verification on Ubuntu 24.04 (no C++ compiler in this environment — see REQUIREMENTS.md).**

---

## Upcoming (not started)

- WP-X1 CBOM inventory committed to each repo (pre-code gate — generator ready at tooling/generate_cbom.py)
- WP-C1 fc PQ crypto module (ML-DSA-87, ML-KEM-1024, SLH-DSA, SP 800-56C combiner, AES-256-GCM, Argon2id)
- WP-C2 Protocol variant types (static_variant key/signature types, account_migrate_pq)
- WP-C3 Consensus hard fork (BTS-PQ-1)
- JS track (WP-J0..J5) and Python track (WP-P0..P4) on separate forks
