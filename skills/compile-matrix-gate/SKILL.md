---
name: compile-matrix-gate
description: >
  Use when auditing toolchain/build matrix gating (WP-C0, Plan Task 0.0):
  Ubuntu 24.04, Boost 1.83+, OpenSSL 3.5, AWS-LC, C++20, CMake 3.16+.
  Triggers: reviewing .github/workflows/ci.yml, CMakeLists.txt, and the
  Docker build files.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# Compile Matrix Gate Audit (BTS-PQ-1-A3 Aligned)

## Overview

The build matrix is the foundation. If the toolchain doesn't build
consistently, nothing else matters. This audit verifies: Ubuntu 24.04
base, Boost 1.83+, OpenSSL 3.5 or AWS-LC, C++20, CMake 3.16+, and the
multi-backend matrix.

This skill aligns with **Spec Section 2.2** and **Plan Task 0.0**.
It covers acceptance gates **AX-R0, AX-R1**.

## When to Use

- Reviewing .github/workflows/ci.yml matrix entries
- Checking CMake minimum version and C++ standard
- Verifying OpenSSL 3.5+ or AWS-LC detection
- Validating Boost 1.83+ requirement

Do NOT use for: functional correctness (other skills).

## Rules (no exceptions)

1. **Ubuntu 24.04 base.** CI runs on ubuntu-24.04. Ubuntu 20.04 not
   supported (Boost too old).

2. **Boost 1.83 minimum.** CMake find_package(Boost 1.83 REQUIRED).
   FC_PQ_IMPL switch controls PQ backend selection.

3. **OpenSSL 3.5 or AWS-LC.** Primary backend OpenSSL 3.5.0+.
   AWS-LC as alternative (statically linked). liboqs optional for
   SLH-DSA.

4. **C++20 required.** CMAKE_CXX_STANDARD 20. No GNU++20 extensions
   without standard equivalent.

5. **CMake 3.16+.** CMAKE_MINIMUM_REQUIRED 3.16.

6. **Multi-backend matrix.** CI matrix entries: openssl-3.5, aws-lc,
   liboqs (optional). All must pass KATs for enabled algorithms.

7. **FC_PQ_IMPL switch.** CMake option controls which PQ backend
   compiles. Default: OpenSSL. AWS-LC and liboqs selectable.

## Checklist (every item, in order)

### Toolchain

1. **Ubuntu 24.04 CI.** .github/workflows/ci.yml runs on ubuntu-24.04.
   Evidence: workflow file.
   **Plan Task 0.0**

2. **Boost 1.83+.** CMakeLists.txt requires Boost 1.83. Evidence:
   CMakeLists.txt.
   **Plan Task 0.0**

3. **OpenSSL 3.5+ or AWS-LC.** find_package(OpenSSL 3.5) or AWS-LC
   detection. Evidence: CMakeLists.txt.
   **Plan Task 0.0**

4. **C++20.** CMAKE_CXX_STANDARD 20. Evidence: CMakeLists.txt.
   **Plan Task 0.0**

5. **CMake 3.16+.** CMAKE_MINIMUM_REQUIRED 3.16. Evidence: CMakeLists.txt.
   **Plan Task 0.0**

### Multi-Backend Matrix

6. **Matrix entries.** CI has: openssl-3.5, aws-lc, liboqs (optional).
   All build witness_node and all_tests.
   Evidence: .github/workflows/ci.yml.
   **Plan Task 0.0**

7. **FC_PQ_IMPL switch.** CMake option controls backend. Default:
   OpenSSL. Evidence: CMakeLists.txt.
   **Plan Task 0.0**

8. **KATs pass on all backends.** Each matrix entry runs KAT tests.
   Evidence: CI logs.
   **Plan Task 0.0**

## Output

```json
{"skill":"compile-matrix-gate","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"CM-01","severity":"Critical|Important|Minor|Note","check":"ubuntu24|boost183|openssl35|aws-lc|cxx20|cmake316|matrix|fc-pq-impl|kats","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["configs not checked"]}
```

Severity: `Critical` = Ubuntu 20.04, Boost < 1.83, OpenSSL < 3.5, C++17,
CMake < 3.16, matrix missing backend, KATs fail on any backend.
`Important` = FC_PQ_IMPL not controlling backend, liboqs optional not
tested. `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- CI runs on Ubuntu 20.04 (Boost too old for PQ).
- Boost 1.82 or lower required.
- OpenSSL 3.0 or 1.1.1 used.
- C++17 standard.
- CMake 3.15 or lower.
- Matrix only tests one backend.
- FC_PQ_IMPL switch missing.