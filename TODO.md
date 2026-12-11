# TODO — PQC Build Space

- [x] Fix missing Python memo context string in spec Appendix F.4 (FIXME-ses-20261211-000107) — added Appendix F.4 documenting BTS-PQ-memo-v1 / -hybrid / -pq exactly as Python uses them
- [x] Verify C++ memo implementation matches Python exactly — verified they DO NOT match; documented interop mismatch in spec Appendix F.4 (C++ uses BTS-PQ-MEMO/v1 via SHA-384 concat+truncate; Python uses BTS-PQ-memo-v1-hybrid/-pq via HKDF-SHA-384 with key/ciphertext binding). Tracked as unresolved interop item in FIXME.md.
- [ ] Fix SLH-DSA key deserialization in pq_key.hpp (FIXME-ses-20261211-000100) — read parameter-set byte first, select 32 vs 64 byte key size, reject invalid parameter set
- [ ] Update serialization_tests.cpp SLH-DSA test to include parameter-set byte prefix; add SLH-DSA-256s round-trip and rejection test vectors
