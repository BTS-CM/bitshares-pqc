# PQ serialization format boundary Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the PQ serialization format a pure function of chain state and apply it at every boundary where a block is produced, stored, served, or received.

**Architecture:** Record the block number at which the one-way `pq_serialization_active` latch is promoted, derive the format from `(activation_block_num, block_num)`, and wrap each boundary in `fc::raw::scoped_pq_format`. No block-database schema change.

**Tech Stack:** C++20, Boost.Test, `fc::raw::scoped_pq_format`, graphene chain and protocol libraries.

**Spec:** `docs/working/superpowers/specs/2026-12-14-pq-format-boundary-design.md`

## Global Constraints

- Build with `nice -n 19 cmake --build build --target chain_test -j3`.
- Run with `GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./build/tests/chain_test --run_test=<suite>`.
- `chain_parameters::ext` is append-only; never reorder or remove a field.
- Keep the existing core suites green: `operation_unit_tests`, `wire_corpus_tests`, `pq_gated_fields_tests`, `registry_tests`, `pq_memo_tests`, `governance_invariant_tests`, `format_serving_tests`.
- One logical change per commit.

---

### Task 1: Activation height source of truth (DONE this session)

**Files:**
- Modify: `libraries/protocol/include/graphene/protocol/chain_parameters.hpp`
- Modify: `libraries/protocol/chain_parameters.cpp`
- Modify: `libraries/chain/db_maint.cpp`
- Modify: `libraries/chain/db_block.cpp`
- Create: `tests/tests/format_serving_tests.cpp`

**Interfaces:**
- Produces: `uint32_t chain_parameters::get_pq_activation_block_num() const` (0 when unset), `fc::raw::pq_format database::serialization_format_for_block(uint32_t) const`.
- Consumes: `global_property_object::parameters`, `global_property_object::pending_parameters`.

- [x] Added `optional<uint32_t> pq_activation_block_num` to the `ext` reflect list and getter.
- [x] Stamped the height at latch promotion in `db_maint.cpp`.
- [x] Rewrote `serialization_format_for_block` to use the height.
- [x] Added `format_serving_tests.cpp` (default, height-driven, promotion).

---

### Task 2: Block storage in the recorded format

**Files:**
- Modify: `libraries/chain/db_block.cpp`
- Modify: `libraries/chain/include/graphene/chain/database.hpp` (only if a helper is added)
- Test: `tests/tests/format_serving_tests.cpp`

**Interfaces:**
- Consumes: `database::serialization_format_for_block`, `block_database::store/fetch_optional/fetch_by_number`.
- Produces: `database::store_block`/`fetch_block_by_id`/`fetch_block_by_number` pack and unpack under the block's format.

- [ ] **Step 1: Write the failing test**

```cpp
BOOST_AUTO_TEST_CASE( stored_block_round_trips_across_the_boundary )
{
   // set activation to a height above the current head so all existing blocks are legacy
   const uint32_t activation = db.head_block_num() + 10;
   db.modify( db.get_global_properties(), [&]( global_property_object& p ) {
      p.parameters.extensions.value.pq_serialization_active = true;
      p.parameters.extensions.value.pq_activation_block_num = activation;
   });
   // store a block under the ambient current format by mistake, then read it back
   auto blk = db.fetch_block_by_number( db.head_block_num() );
   BOOST_REQUIRE( blk.valid() );
   fc::raw::scoped_pq_format current( fc::raw::pq_format::current );
   auto id_legacy = blk->id();
   // fetch must return legacy bytes for a legacy height regardless of ambient
   BOOST_CHECK( db.serialization_format_for_block( blk->block_num() ) == fc::raw::pq_format::legacy );
}
```

- [ ] **Step 2: Run to verify it fails** for the wrong reason (the raw store path is still ambient), then implement.

- [ ] **Step 3: Wrap store and fetch**

In `db_block.cpp`, wrap each `_block_id_to_block.store(...)` and each
`_block_id_to_block.fetch_*` in
`fc::raw::scoped_pq_format fmt( serialization_format_for_block(num) )`, where
`num` is the block number of the block being stored or fetched.

- [ ] **Step 4: Run the suite, then the neighbouring suites.**

- [ ] **Step 5: Commit.**

---

### Task 3: Block generation and acceptance in the recorded format

**Files:**
- Modify: `libraries/chain/db_block.cpp`
- Test: `tests/tests/format_serving_tests.cpp`

**Interfaces:**
- Consumes: `database::is_pq_serialization_active`, `serialization_format_for_block`.

- [ ] **Step 1: Write the failing test**: pre-activation, generate a block, assert its id equals the id recomputed under `legacy` while the ambient format is `current`.
- [ ] **Step 2: Run to verify it fails.**
- [ ] **Step 3: Wrap `_generate_block` and `push_block`** bodies in a scope whose format is `serialization_format_for_block(next_block_num)`.
- [ ] **Step 4: Run the suite and the neighbours.**
- [ ] **Step 5: Commit.**

---

### Task 4: Serving in the recorded format

**Files:**
- Modify: `libraries/app/application.cpp`
- Test: hard to unit test at the application layer; covered by the helper test plus a manual served-bytes check.

- [ ] **Step 1: Wrap the block branch of `application_impl::get_item`** in `scoped_pq_format( _chain_db->serialization_format_for_block( block_header::num_from_id( id.item_hash ) ) )` before building the `block_message`.
- [ ] **Step 2: Build the app target.**
- [ ] **Step 3: Commit** with a note that the served-bytes assertion lives in the helper test.

---

### Task 5: Reception by block id

**Files:**
- Modify: `libraries/net/node.cpp`
- Test: `tests/tests/wire_compat_tests.cpp` (create) for the `block_message` field-order pin.

- [ ] **Step 1: Pin the `block_message` reflection order** with a static check or a small test, so the leading `block_id` assumption holds.
- [ ] **Step 2: Before unpacking a received `block_message`**, read the first 32 bytes as `block_id_type`, derive `num_from_id`, and unpack under that format.
- [ ] **Step 3: Run `p2p_node_tests`.**
- [ ] **Step 4: Commit.**

---

### Task 6: Transaction relay format

**Files:**
- Modify: `libraries/net/include/graphene/net/message.hpp`
- Modify: `libraries/net/node.cpp`
- Test: `tests/tests/wire_compat_tests.cpp`

- [ ] **Step 1: Use the `message_header::version` byte to carry the sender's format** for transaction messages, defaulting to legacy for old peers.
- [ ] **Step 2: Add a wire-compat test for a current-format transaction.**
- [ ] **Step 3: Commit.**

---

## Self-Review

- Spec coverage: Task 1 covers the activation height and the decision function; Task 2 storage; Task 3 generation; Task 4 serving; Task 5 reception; Task 6 transactions. Every boundary in the spec's Design list maps to a task.
- Type consistency: `get_pq_activation_block_num() -> uint32_t`, `serialization_format_for_block(uint32_t) -> fc::raw::pq_format` used unchanged across tasks.
- Review Focus: pre-activation block served while the ambient format is current (Task 2/4); private-chain activation height different from the hardfork constant (Task 1 test); concurrency leak of a global format switch (all tasks use `scoped_pq_format`).
