# JS operations.js regeneration plan (JS-06 / JS-14)

**Spec:** `docs/working/superpowers/specs/2026-12-14-js-operations-regeneration-design.md`

## Phase 1: Reflector

- [x] 1.1 Fix `object_downcast_t` use so object ids render `protocol_id_type("<name>")`.
- [x] 1.2 Add `js_name` and `serializer` specializations for `pq_gated<T>`, `std::pair<K,V>`, and `zero_initialized_array<unsigned char,N>`.
- [x] 1.3 Add no-emit mappings for `public_key_type`, `pq_public_key_type`, `signature_type`, `pq_signature_type`, and `extensions_type`.
- [x] 1.4 Give unnamed `static_variant` instantiations stable identifiers.
- [x] 1.5 Rebuild `js_operation_serializer`; confirm output contains no `pq_gated,` bare fields, no `pair<...>`, no `zero_initialized_array<...>`, and no `protocol_id_type("object")` for typed ids.

## Phase 2: JS types

- [x] 2.1 Add `Types.pair`.
- [x] 2.2 Replace `Types.signature_variant` with exact-size `[tag][key_ref(32)][sig]`; implement tag 2 size selection.
- [x] 2.3 Update `lib/ecc/src/SignatureVariant.js` to exact-size encode/decode.
- [x] 2.4 Update `pq_variant_test.js` expectations to BSIP-137.

## Phase 3: Generator

- [x] 3.1 Write `tooling/gen_js_operations.py` (normalization, overrides, marker replacement, prettier).
- [x] 3.2 Write `tooling/check_js_operations_sync.py`.
- [x] 3.3 Run the generator; inspect the diff.

## Phase 4: Verify and repair

- [x] 4.1 Run `npm run test:serializer` and fix failures.
- [x] 4.2 Add a JS test comparing `authority(pq_key_auths)` and `account_migrate_pq` hex against core-produced fixtures.
- [x] 4.3 Run the full JS test suite.
- [x] 4.4 Record evidence and update TODO/FIXME.

## Phase 5: Commit

- [x] 5.1 One commit per logical unit: reflector, JS types, generator, regeneration, tests.

## Outcome

All phases complete. Additional repair landed in core (fc nested dispatch for
exact-size PQ values and dual-format authority) because the generated JS had
no way to match a length-prefixed nested encoding without violating BSIP-137.
