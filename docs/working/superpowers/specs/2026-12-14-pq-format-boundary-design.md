# PQ serialization format boundary

**Date:** 2026-12-14
**FIXME:** FIXME-ses_d8e29e78-20261214-051500 (block serving format helpers dead code)
**Owner repo:** bitshares-core
**Status:** design; Task 1 implemented this session

## Intent

Every block and transaction must be serialized and deserialized in exactly one
wire format that a peer can derive from chain state alone. Today the process
thread-local format starts at `legacy` and no production code ever switches it
to `current`, so `pq_gated` fields are dropped from every block and transaction
that is stored, signed, served, or relayed after activation. The three dead
helpers (`serialization_format_for_block`, `fetch_block_for_serving`, and the
`get_item` path that ignores them) are a symptom, not the defect.

## Findings that set the scope

- `fc::raw::get_pq_format()` defaults to `legacy`. Grep for `set_pq_format`
  finds no production caller outside the two scoped uses in
  `libraries/protocol/block.cpp:97` (PQ block signing digest) and
  `libraries/chain/db_block.cpp:1247` (state hash).
- Block and transaction ids are format-keyed and cached
  (`block.cpp:49`, `transaction.cpp:77`), so the codebase already expects the
  format to change. Nothing switches it.
- `block_database::store` packs with the ambient format
  (`block_database.cpp:93`) and the read paths unpack with the ambient format
  (`:171`, `:200`, `:241`). With the ambient stuck at legacy, post-activation
  `state_anchor` and `witness_pq_signature` are stored as zero bytes and the
  PQ signature is lost across a restart or a peer transfer.
- `application_impl::get_item` (`application.cpp:825`) packs the served block
  with the ambient format and never consults
  `serialization_format_for_block`.
- The P2P handshake advertises `pq_format` from a hardcoded 2030 timestamp
  (`node.cpp:1526`) and rejects a mismatch (`:1684-1693`), while the serializer
  that would use it is never switched on.

## Goals

- One source of truth for the format of a given block: the recorded PQ
  activation height.
- Generation, storage, serving, and reception all use that height.
- A peer can derive the format of an incoming block from the block id, which it
  can read before it unpacks the block.

## Non-goals

- Activating the fork on mainnet.
- Changing the wire format itself or the PQ value codecs.
- Transaction messages, which carry no block number. The message header has a
  version byte that can carry the sender's format; that is a separate task.

## Anti-goals

- Using the compile-time `HARDFORK_BTS_PQ_1_TIME` as the activation point, which
  is wrong on a private chain or a testnet.
- A local-only fix that lets serving disagree with storage.
- Switching the process format globally without a scope, which leaks across
  concurrent work.

## Approaches

1. Record the activation height in `chain_parameters` when the one-way latch is
   promoted, then derive the format from `(activation_height, block_num)` and
   apply it with `scoped_pq_format` at each boundary. Append-only extension
   field, no block-database schema change, works for private chains. Chosen.
2. Store a format byte per block in the block-database index entry. Local only,
   but changes the on-disk index layout (`sizeof(index_entry)`), breaking every
   existing database, and still needs the ambient format correct at write time.
   Rejected.
3. Carry the format in the message header version byte and set it at block
   production. Necessary for transaction relay, but a protocol change that does
   not by itself fix storage or historical serving. Deferred to its own task.

## Design

- `chain_parameters::ext::pq_activation_block_num` (optional `uint32_t`,
  appended last). `get_pq_activation_block_num()` returns 0 when unset.
- `db_maint.cpp` promotion stamps the height with `next_block.block_num() + 1`
  the first time `pq_serialization_active` is true. The maintenance block was
  generated and stored under the previous parameters, so it stays legacy; the
  first current-format block is the one after it.
- `database::serialization_format_for_block(block_num)` returns `current` iff
  `activation != 0 && block_num >= activation`, else `legacy`.
- Boundaries that must wrap work in
  `fc::raw::scoped_pq_format(serialization_format_for_block(num))`:
  - generation and acceptance (`database::push_block`, `_generate_block`),
  - block-database store and fetch (through the `database` wrappers, which know
    the block number),
  - serving (`application_impl::get_item` block branch).
- Reception: before unpacking a `block_message`, read its leading `block_id`,
  derive `block_header::num_from_id`, and unpack under
  `serialization_format_for_block(num)`.

## Constraints

- Append-only reflection for `chain_parameters::ext`; never reorder existing
  fields.
- `nice -n 19` and `-j3` for every build.
- Every change compiles and passes the existing core suites.
- No consensus change without a test that fails before and passes after.

## Risks

- A block produced before this change but after activation (none exist, the fork
  is not active) would be stored in the wrong format. Migration note required if
  any testnet activated.
- Reception peek assumes `block_message` serializes `block_id` before `block`.
  Confirm the reflection order and pin it with a test.

## Acceptance criteria

- `format_serving_tests` passes: no-activation default, height-driven decision,
  and promotion stamping the height.
- Storing and re-reading a block across the activation boundary yields the same
  block id and the same bytes.
- Serving a pre-activation block while the ambient format is `current` still
  yields bytes whose id matches the requested id.
- `serialization_format_for_block` never reads the hardfork constant.

## Task order

1. Activation height field, getter, promotion stamp, decision function, tests.
   Implemented this session.
2. Wrap block-database store and fetch paths with the per-block format and add
   a store/fetch round-trip test across the boundary.
3. Wrap block generation and acceptance so produced blocks serialize in the
   format of their height.
4. Wrap `application_impl::get_item` for the block branch.
5. Reception peek by block id, plus a `block_message` field-order pin.
6. Transaction relay format via the message header version byte.

## Rulings during implementation

- The activation height is the first block produced under the new parameters,
  not the block that promoted them. Cost if wrong: the promotion block is
  decoded with the current format while its stored bytes are legacy, so its id
  no longer matches.
- Fork-switch loops scope each block individually rather than the whole branch,
  because a branch can cross the activation height. Cost if wrong: a block on
  the far side of the boundary is packed in its neighbour's format.
