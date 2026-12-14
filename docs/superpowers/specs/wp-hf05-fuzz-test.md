# Spec: HF-05 HF Visitor Fuzz Test

## Problem
The `graphene::protocol::operation` static_variant (80 tags, 0–79) is the single source of truth for wire format. Any shift in tag order breaks replay of all historical blocks after the shifted tag. The fee_parameters table derives from operation via `transform_to_fee_parameters`, so it shifts identically. Both must remain append-only forever (tags 0–77 frozen).

## Goal
Build a libFuzzer-based harness that validates operation round-trip serialization across all hardfork formats (legacy, current) for all 80 operation tags.

## Requirements

### Must Have
1. **Enumerate all 80 operation tags** via FC reflection (`graphene::protocol::operation::tags()` or similar)
2. **For each tag**: construct a valid operation instance (default constructor or builder)
3. **Pack under both formats**: `pq_format::legacy` and `pq_format::current`
4. **Unpack into fresh operation** and assert:
   - `which()` matches original tag
   - Byte-for-byte round-trip equality (pack → unpack → pack == original)
5. **Run at synthetic block timestamps**:
   - Pre-HF (legacy only)
   - During activation window (legacy + current)
   - Post-HF (current only)
6. **Seed corpus** from `docs/operation-tags.csv` and hand-written valid operations
7. **Target**: 1M iterations nightly under ASan+UBSan

### Nice to Have
- Use `fc::optional` for fields that only exist in certain HF versions
- Cross-ref: Depends on Task 1.5 (tag table restoration) and Task 1.7 (wire fixture corpus)
- AX-R3/AX-R4/AX-R5 (Phase 1 gate) require wire compatibility

## Acceptance Criteria
1. Fuzz harness compiles and links (`tests/fuzz/hf_visitor_fuzz.cpp`)
2. Harness runs without crashes for 1M iterations
3. Corpus seeds from `docs/operation-tags.csv` work
4. CI integration: nightly job runs fuzz test under ASan+UBSan
5. No regressions in existing serialization tests

## Files to Create/Modify
- `tests/fuzz/hf_visitor_fuzz.cpp` (new)
- `tests/fuzz/CMakeLists.txt` (add target)
- `.github/workflows/fuzz.yml` (add nightly job if not present)
- `docs/operation-tags.csv` (ensure exists for seeding)

## Constraints
- Must use FC reflection to enumerate tags (single source of truth)
- Must test both `pq_format::legacy` and `pq_format::current`
- Must handle `fc::optional` fields for HF-version-specific fields
- Must not break existing test suite