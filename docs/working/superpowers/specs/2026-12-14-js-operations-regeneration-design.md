# JS operations.js regeneration design (JS-06 / JS-14)

**Date:** 2026-12-14
**TODO items:** JS-06/JS-14 (Important), plus wire defects found while scoping.
**Owner repo:** bitshares-js (generator emits from bitshares-core).

## Intent

`repos/bitshares-js/lib/serializer/src/operations.js` is supposed to be generated
from core's `programs/js_operation_serializer`. In practice it was hand edited.
Three wire defects follow from that:

1. `account_migrate_pq` uses fields that do not exist in core
   (`new_owner_threshold`, `new_owner_keys`, ...), while core has `owner`,
   `active`, `new_memo_key`, `migrate_address_auths`, `address_keys`.
2. `unblind_to_pq_account_operation` appends an `extensions` field that core
   does not serialize.
3. `signature_variant` uses varint `[tag][len][data]`, but BSIP-137 and core
   `pq_signature.hpp` require exact size `[tag][key_ref(32)][sig]`.

The JS serializer therefore cannot produce byte-identical PQ transactions.
AX-J1 (100 percent byte-identical interop) fails.

## Goals

- One command regenerates the generated section of `operations.js` from a
  freshly built core reflector.
- Every PQ type in JS matches BSIP-137 exact-size encoding.
- A check script fails when a hand edit drifts from the generated output.
- Existing JS serializer tests pass after correcting expectations to BSIP-137.

## Non-goals

- Legacy-format authority replay in JS. JS is a client for current format.
- Rewriting unrelated JS SDK modules.
- Changing core consensus code.

## Approach

Fix the reflector, then generate, then verify.

### Reflector changes (`programs/js_operation_serializer/main.cpp`)

| Core type | JS descriptor |
|-----------|---------------|
| `fc::raw::pq_gated<T>` | `pq_gated(<T>)`, init T |
| `std::pair<K,V>` | `pair(<K>, <V>)`, init K and V |
| `fc::zero_initialized_array<unsigned char,N>` | `bytes(N)` |
| `public_key_type` | `public_key`, no serializer emitted |
| `pq_public_key_type` | `public_key_variant`, no serializer emitted |
| `signature_type` | `bytes(65)`, no serializer emitted |
| `pq_signature_type` | `signature_variant`, no serializer emitted |
| `extensions_type` | `set(future_extensions)` |
| object ids | `protocol_id_type("<name>")` (fix the const-ref downcast) |

Unnamed `fc::static_variant` instantiations get a stable generated identifier
(`static_variant_1`, ...) so the emitted `var` declaration is valid JS.

`extension<options_type>` fields (`call_order_update`, `limit_order_create`)
keep explicit field definitions from an override table in the generator.

### Generator (`tooling/gen_js_operations.py`)

1. Run the reflector binary.
2. Normalize names:
   - `graphene_protocol_X_operation::fee_params` -> `X_operation_fee_parameters`
   - `graphene_protocol_X` -> `X`
   - `graphene_custom_operations_X` -> `X`
   - `_weight_threshold` field label -> `weight_threshold`
   - descriptor prefixes `graphene_protocol::` removed
3. Apply overrides for custom extension fields.
4. Replace only the text between the generated-code markers in
   `operations.js`.
5. Format with the repo's prettier.

The hand-written header, custom types, and export footer stay in the file.

### Type fixes (`lib/serializer/src/types.js`, `lib/ecc/src/SignatureVariant.js`)

- Add `Types.pair`.
- Replace `Types.signature_variant` with an exact-size type:
  tag byte, 32-byte key ref, then signature bytes sized by tag.
  Tag 2 reads the SLH-DSA parameter-set byte and picks 7856 or 29792 total.
- Update `SignatureVariant` to exact-size encode/decode and read sizes by tag.

### Verification

- `tooling/check_js_operations_sync.py` regenerates to a temp file and diffs.
- A JS test serializes an authority with `pq_key_auths` and an
  `account_migrate_pq` operation and compares hex to core's serialization.
- Existing JS tests run.

## Risks

- Renaming generated identifiers changes JS internals. The generator keeps
  public names stable through the normalization table; tests catch breakage.
- Prettier version drift. The check uses the repo's pinned prettier.

## Outcome (2026-12-14)

Implemented as designed, with three additions found during the build.

1. **fc nested-dispatch repair.** The reflected `fc::raw` dispatch
   (`if_reflected` -> `if_enum` -> reflector) bypassed the exact-size codecs,
   so a `pq_public_key_type` or `pq_signature_type` nested in a map, pair,
   vector or static_variant was serialized as `tag || varint(len) || data`
   instead of the BSIP-137 `tag || data(n)`. `authority` had the same defect,
   which also disabled the legacy/current format switch for nested
   authorities. Exact-size specializations now live in `pq_key.hpp`,
   `pq_signature.hpp` and `authority.hpp`, and `types.hpp` includes
   `pq_key.hpp` so every translation unit sees them. Core test
   `pq_nested_exact_size_serialization_test` pins the sizes.
2. **Lazy generated codecs.** Generated static variants can be mutually
   recursive with the serializers that use them (`restriction.argument`
   contains `vector<restriction>`). The generator wraps every generated
   `static_variant` in `types.lazy` and hoists them to the top of the block.
   `operation` keeps the header placeholder and is filled with
   `operation.st_operations = [...]`.
3. **Core wire oracle.** `tooling/pq_wire_interop.cpp` packs an authority,
   a signed transaction, `unblind_to_pq_account` and `account_migrate_pq`
   with the C++ serializer and writes
   `repos/bitshares-js/test/fixtures/pq_wire_interop.json`.
   `test/serializer/pq_wire_interop_test.js` asserts byte equality, which is
   the AX-J1 gate.
