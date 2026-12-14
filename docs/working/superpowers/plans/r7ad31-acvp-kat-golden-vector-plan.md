# BTS-PQ-1 R7-AD-31: ACVP KAT Golden Vector Fixture Plan

**Spec:** `docs/working/specs/r7ad31-acvp-kat-golden-vector-spec.md`  
**Status:** Draft  
**Depends on:** WP-C1 (fc PQ crypto module — complete), `pq_acvp_vectors.hpp` (complete)

## Task Index

| Task | Outcome | Depends on |
|------|---------|------------|
| T-1 | Verify current ACVP tests pass and inspect existing fixture placeholders | none |
| T-2 | Create fixture generation script that reads `pq_acvp_vectors.hpp` and writes JSON fixtures | T-1 |
| T-3 | Generate all 8 fixture files with real ACVP vectors | T-2 |
| T-4 | Write verification script that compares JSON fixtures against C++ constexpr values | T-2 |
| T-5 | Run verification script; confirm all fixtures match C++ header | T-4 |
| T-6 | Run `pq_acvp_kat_test.cpp` and `run_pq_kat.sh`; confirm all pass | T-5 |
| T-7 | Commit all changes | T-6 |

## Task Details

### T-1: Baseline verification

**Command:**
```bash
cd /workspace/repos/bitshares-core/_build && ./libraries/fc/tests/all_tests --run_test=acvp_*
```
**Expected:** 7 test cases, no errors detected.

**Manual inspection:** Read all 6 files in `build/fixtures/core/` to confirm each contains `EXAMPLE_REPLACE_WITH_ACVP_KAT_VALUE`.

### T-2: Create fixture generation script

Create `tooling/generate_acvp_golden_vectors.py` (already exists — verify it works). The script must:

1. Parse `pq_acvp_vectors.hpp` to extract all `fc_acvp::` constexpr hex strings.
2. For each vector, compute byte sizes and validate against `EXPECTED_SIZES`.
3. Write JSON fixtures to `build/fixtures/core/` following the `interop-fixture/v1` schema.
4. Include provenance metadata (vsId, tcId, isSample, retrieval date, SHA-384 of source).

**Files created:** `tooling/generate_acvp_golden_vectors.py` (update existing)

### T-3: Generate all 8 fixture files

Run the generator to produce:

- `mldsa87-keygen.json` — seed, pk, sk from `ML_DSA_87_KEYGEN_*`
- `mldsa87-sign.json` — sign/verify round-trip using keygen seed
- `mldsa87-verify.json` — negative sigVer from `ML_DSA_87_SIGVER_*` (valid: false)
- `mlkem1024-keygen.json` — ek, dk from `ML_KEM_1024_KEYGEN_*`
- `mlkem1024-encaps.json` — encaps round-trip (ct, ss)
- `mlkem1024-decaps.json` — decaps from `ML_KEM_1024_DECAPS_*` (dk, ct, ss)
- `slhdsa128s-keygen.json` — pk, sk from `SLH_DSA_128S_KEYGEN_*`
- `slhdsa128s-verify.json` — negative sigVer from `SLH_DSA_128S_SIGVER_*` (valid: false)

**Files modified:** 6 existing placeholder files in `build/fixtures/core/`  
**Files created:** 2 new files (`slhdsa128s-keygen.json`, `slhdsa128s-verify.json`)

### T-4: Write verification script

Create `tooling/verify_acvp_fixtures.py` that:

1. Loads each JSON fixture from `build/fixtures/core/`.
2. Parses `pq_acvp_vectors.hpp` to extract the corresponding `fc_acvp::` constexpr.
3. Compares hex values byte-for-byte.
4. Reports any mismatch with file name, field name, expected vs actual.

### T-5: Run verification

**Command:**
```bash
python3 tooling/verify_acvp_fixtures.py
```
**Expected:** All fixtures match C++ header values; exit code 0.

### T-6: Run KAT tests

**Commands:**
```bash
cd /workspace/repos/bitshares-core/_build && ./libraries/fc/tests/all_tests --run_test=acvp_*
./tooling/run_pq_kat.sh
```
**Expected:** 7 test cases pass; runner exits 0.

### T-7: Commit

Commit all changed and new files with a conventional commit message.

## Evidence Rules

Each task must record: command, exit code, last 20 lines of output, number of test cases. No task is complete without this evidence in the commit body.
