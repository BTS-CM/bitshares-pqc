# liboqs Commit Pin (BTS-PQ-1 BF-05)

Pinned liboqs version used for ML-DSA-87 / ML-KEM-1024 / SLH-DSA crypto:

- **Version:** 0.11.0 (from `oqsconfig.h`: `OQS_VERSION_TEXT "0.11.0"`)
- **Install path:** `/workspace/tooling/liboqs_install`
- **Algorithms:** FIPS 203 ML-KEM-1024, FIPS 204 ML-DSA-87, FIPS 205 SLH-DSA
- **Referenced by:** `repos/bitshares-core/libraries/fc/CMakeLists.txt` (dual verifier backend)

To update the pin, rebuild liboqs from the desired commit, reinstall to
`/workspace/tooling/liboqs_install`, and update `OQS_VERSION_TEXT` here.
