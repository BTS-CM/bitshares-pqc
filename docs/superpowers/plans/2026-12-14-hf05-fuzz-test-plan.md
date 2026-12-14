# Implementation Plan: HF-05 HF Visitor Fuzz Test

## Objective
Create a libFuzzer harness that validates operation round-trip serialization across all hardfork formats for all 80 operation tags.

## Phase 1: Prerequisites (Day 1)

### Task 1.1: Verify operation tags CSV exists
```bash
cat docs/operation-tags.csv
```
Should list all 80 tags with names.

### Task 1.2: Check existing fuzz infrastructure
```bash
ls tests/fuzz/
cat tests/fuzz/CMakeLists.txt
cat .github/workflows/fuzz.yml
```
Verify `pq_codec_fuzz.cpp` exists and CI workflow has nightly fuzz job.

### Task 1.3: Understand operation reflection
```bash
grep -n "static_variant" libraries/protocol/include/graphene/protocol/operations.hpp
grep -n "operation::tags" libraries/protocol/operations.cpp
```
Find how to enumerate all tags programmatically.

## Phase 2: Implement Fuzz Harness (Day 1-2)

### Task 2.1: Create `tests/fuzz/hf_visitor_fuzz.cpp`
Key components:
1. **Tag enumeration**: Use FC reflection to get all 80 tags
2. **Operation construction**: Default-construct each tag's operation type
3. **Format testing**: Pack/unpack under `pq_format::legacy` and `pq_format::current`
4. **Assertions**: Tag match + byte equality
5. **Timestamp simulation**: Use `fc::raw::scoped_pq_format` with synthetic block times

### Task 2.2: Add to `tests/fuzz/CMakeLists.txt`
- Add `hf_visitor_fuzz` target
- Link against `graphene_chain`, `graphene_protocol`, `fc`, libFuzzer

### Task 2.3: Update `.github/workflows/fuzz.yml`
- Add `hf_visitor_fuzz` to nightly matrix
- Run under ASan+UBSan

## Phase 3: Corpus Generation (Day 2)

### Task 3.1: Generate seed corpus
- Run harness once with `-runs=1` to generate initial corpus
- Or manually create seeds from `docs/operation-tags.csv`

### Task 3.2: Add hand-written valid operations
- For complex ops (proposal_create, account_migrate_pq, etc.)
- Store in `tests/fuzz/corpus/hf_visitor/`

## Phase 4: Build & Test (Day 2-3)

### Task 4.1: Build
```bash
cd /workspace/repos/bitshares-core
nice -n 19 cmake --build build --target hf_visitor_fuzz -j3
```

### Task 4.2: Quick sanity run
```bash
./build/tests/fuzz/hf_visitor_fuzz -runs=1000
```

### Task 4.3: Nightly-style run
```bash
./build/tests/fuzz/hf_visitor_fuzz -runs=1000000 -max_total_time=3600
```

## Phase 5: CI Integration (Day 3)

### Task 5.1: Verify workflow
Check `.github/workflows/fuzz.yml` includes new target in nightly job.

### Task 5.2: Push and verify CI
- Commit and push
- Watch nightly run for regressions

## Phase 6: Audit & Revise

### Task 6.1: Run audit skill
Invoke `pqc-protocol-variant-audit` to verify no wire-format regressions.

### Task 6.2: Fix any issues
- Address crashes, assertion failures
- Add more corpus seeds if coverage low

## Phase 7: Commit

### Task 7.1: Stage and commit
```bash
git add tests/fuzz/hf_visitor_fuzz.cpp tests/fuzz/CMakeLists.txt
git commit -m "test: add HF-05 HF visitor fuzz test for operation round-trip"
```

## Dependencies
- `docs/operation-tags.csv` must exist (Task 1.7)
- Tag table restoration complete (Task 1.5)
- Wire fixture corpus available (Task 1.7)

## Risk Mitigation
- If libFuzzer not available: use AFL++ or custom loop
- If operation construction fails: add builders for complex ops
- If corpus too small: generate more via `-runs=1` with dictionary