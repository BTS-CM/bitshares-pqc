# PQ signature store coverage Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prove `graphene::protocol::pq_signature_store` enforces every cheap-rejection rule, its budgets and accessors, and the hybrid-leg digest binding, and fix any defect the suite exposes.

**Architecture:** A single Boost.Test suite in `tests/tests/pq_signature_store_tests.cpp`, picked up by the existing `file(GLOB UNIT_TESTS "tests/*.cpp")`. Tests construct `pq_signature_type` envelopes directly and drive `pq_signature_store::add()` and its accessors. No crypto keys, no chain, no network are needed because `add()` runs no crypto.

**Tech Stack:** C++20, Boost.Test, fc (`fc::sha256`, `fc::sha384`, `fc::exception`), graphene protocol library.

**Spec:** `docs/working/superpowers/specs/2026-12-14-rf004-pq-signature-store-design.md`

## Global Constraints

- Build on low priority with `nice -n 19 cmake --build build --target chain_test -j3`. Never bare `-j` or `-j$(nproc)`.
- Run tests with `GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./build/tests/chain_test --run_test=<suite>`.
- One logical change per commit, conventional commit message.
- Do not change the landed `pq_signature_store` API, which `db_block.cpp` and `database_api.cpp` call.
- `pq_signature_type` wire sizes: tag 0 = 4627, tag 1 = 3309, tag 3 = 4692, tag 2 = leading parameter byte 0x03 with 7856 total or 0x07 with 29792 total.
- Rejection order inside `add()`: unsupported tag, wrong length, duplicate `key_ref`, count cap, byte cap.
- Any production fix gets its own regression case and a FIXME.md note with sessionID and timestamp.
- The C++ test suite file is picked up by glob; do not add it to `tests/CMakeLists.txt`.

## Review Focus

- Inputs the store must reject before any allocation growth: over-length payloads, unsupported tags, duplicate key references, and empty SLH-DSA payloads. The tests below exercise each.
- A store that accepts silently after a rejection: the batch rejection case asserts size is unchanged after 50,000 failures.
- The queued work item for RF-004 reads "variants" as unit-delimited tuples, for example `[classical]` then `[pq]`.

---

## File Structure

- Create: `repos/bitshares-core/tests/tests/pq_signature_store_tests.cpp`, one suite, one concern.
- Modify (only if a test fails): `repos/bitshares-core/libraries/protocol/src/pq_authorization.cpp`.
- Modify (only if a test fails): `repos/bitshares-core/libraries/protocol/include/graphene/protocol/pq_authorization.hpp`.

---

### Task 1: Store acceptance, rejection, and accessors

**Files:**
- Create: `repos/bitshares-core/tests/tests/pq_signature_store_tests.cpp`
- Modify (conditional): `repos/bitshares-core/libraries/protocol/src/pq_authorization.cpp`

**Interfaces:**
- Consumes: `graphene::protocol::pq_signature_store`, `pq_signature_type`, exception types `pq_signature_invalid_tag`, `pq_signature_over_length`, `pq_signature_duplicate_key_ref`, `pq_signature_count_exceeded`, `pq_signature_byte_budget_exceeded`.
- Produces: suite `pq_signature_store_tests` with the cases named below.

- [ ] **Step 1: Write the failing tests**

Header and helper:

```cpp
#include <boost/test/unit_test.hpp>
#include <graphene/protocol/pq_authorization.hpp>
#include <fc/crypto/sha256.hpp>
#include <graphene/protocol/pq_signature.hpp>

using namespace graphene::protocol;

BOOST_AUTO_TEST_SUITE( pq_signature_store_tests )

static pq_signature_type make_sig( uint8_t tag, unsigned char key_ref_byte,
                                   size_t sig_size, int param_byte = -1 )
{
   std::vector<char> payload( sig_size, 0x42 );
   if( param_byte >= 0 && !payload.empty() )
      payload[0] = static_cast<char>( param_byte );
   fc::sha256 key_ref;
   std::fill( key_ref.data(), key_ref.data() + key_ref.data_size(), key_ref_byte );
   return pq_signature_type( tag, key_ref, payload );
}

template<typename Ex, typename Fn>
static void expect_sig_exception( Fn fn )
{
   bool threw = false;
   try { fn(); }
   catch( const Ex& ) { threw = true; }
   catch( const fc::exception& e ) { BOOST_FAIL( "wrong exception: " << e.to_detail_string() ); }
   BOOST_CHECK( threw );
}
```

Cases (exact assertions):

```cpp
BOOST_AUTO_TEST_CASE( valid_ml_dsa_87_accepted )
{
   pq_signature_store store;
   store.add( make_sig( 0, 0x01, 4627 ) );
   BOOST_CHECK_EQUAL( store.size(), 1u );
   BOOST_CHECK_EQUAL( store.total_bytes(), 1u + 32u + 4627u );
   BOOST_CHECK( store.has_key_ref( make_sig(0,0x01,1).key_ref() ) );
   auto* found = store.find_signature( make_sig(0,0x01,1).key_ref() );
   BOOST_REQUIRE( found != nullptr );
   BOOST_CHECK_EQUAL( found->sig().size(), 4627u );
}

BOOST_AUTO_TEST_CASE( invalid_tag_rejected )
{
   pq_signature_store store;
   expect_sig_exception<pq_signature_invalid_tag>( [&]{ store.add( make_sig( 4, 0x02, 1 ) ); } );
   BOOST_CHECK_EQUAL( store.size(), 0u );
}

BOOST_AUTO_TEST_CASE( over_length_rejected )
{
   pq_signature_store store;
   expect_sig_exception<pq_signature_over_length>( [&]{ store.add( make_sig( 0, 0x03, 4626 ) ); } );
   BOOST_CHECK_EQUAL( store.size(), 0u );
}

BOOST_AUTO_TEST_CASE( under_length_rejected )
{
   pq_signature_store store;
   expect_sig_exception<pq_signature_over_length>( [&]{ store.add( make_sig( 0, 0x04, 4628 ) ); } );
   BOOST_CHECK_EQUAL( store.size(), 0u );
}

BOOST_AUTO_TEST_CASE( slh_dsa_parameter_sets )
{
   pq_signature_store store;
   store.add( make_sig( 2, 0x11, 7856, 0x03 ) );
   store.add( make_sig( 2, 0x12, 29792, 0x07 ) );
   BOOST_CHECK_EQUAL( store.size(), 2u );
   expect_sig_exception<pq_signature_over_length>( [&]{ store.add( make_sig( 2, 0x13, 7856, 0x05 ) ); } );
   expect_sig_exception<pq_signature_over_length>( [&]{ store.add( make_sig( 2, 0x14, 0 ) ); } );
}

BOOST_AUTO_TEST_CASE( duplicate_key_ref_rejected )
{
   pq_signature_store store;
   store.add( make_sig( 0, 0x05, 4627 ) );
   expect_sig_exception<pq_signature_duplicate_key_ref>( [&]{ store.add( make_sig( 0, 0x05, 4627 ) ); } );
   BOOST_CHECK_EQUAL( store.size(), 1u );
}

BOOST_AUTO_TEST_CASE( count_cap_enforced )
{
   pq_signature_store store( 2, 1000000 );
   store.add( make_sig( 0, 0x21, 4627 ) );
   store.add( make_sig( 0, 0x22, 4627 ) );
   expect_sig_exception<pq_signature_count_exceeded>( [&]{ store.add( make_sig( 0, 0x23, 4627 ) ); } );
}

BOOST_AUTO_TEST_CASE( byte_budget_enforced )
{
   pq_signature_store store( 10, 100 );
   expect_sig_exception<pq_signature_byte_budget_exceeded>( [&]{ store.add( make_sig( 0, 0x31, 4627 ) ); } );
   BOOST_CHECK_EQUAL( store.size(), 0u );
   BOOST_CHECK_EQUAL( store.total_bytes(), 0u );
}

BOOST_AUTO_TEST_CASE( accessors_stable )
{
   pq_signature_store store;
   store.add( make_sig( 0, 0x41, 4627 ) );
   store.add( make_sig( 1, 0x42, 3309 ) );
   store.add( make_sig( 3, 0x43, 4692 ) );
   BOOST_CHECK_EQUAL( store.size(), 3u );
   BOOST_CHECK_EQUAL( store.key_refs().size(), 3u );
   BOOST_CHECK_EQUAL( store.signatures().size(), 3u );
   BOOST_CHECK( store.find_signature( make_sig(1,0x42,1).key_ref() ) != nullptr );
   BOOST_CHECK( store.find_signature( make_sig(1,0x44,1).key_ref() ) == nullptr );
}
```

- [ ] **Step 2: Run the tests to verify the suite is found and failing**

Run: `nice -n 19 cmake --build build --target chain_test -j3` then
`GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./build/tests/chain_test --run_test=pq_signature_store_tests`
Expected before the file exists: "no test cases matching filter". After adding the file, expected PASS if the landed code is correct, or a specific failure naming the broken rule.

- [ ] **Step 3: Fix any failing rule in `pq_authorization.cpp`**

Only if Step 2 fails. Keep the landed signature. The fix preserves the rejection order: tag, length, duplicate key ref, count cap, byte cap.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./build/tests/chain_test --run_test=pq_signature_store_tests`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/tests/pq_signature_store_tests.cpp \
        libraries/protocol/src/pq_authorization.cpp \
        libraries/protocol/include/graphene/protocol/pq_authorization.hpp
git commit -m "test(protocol): cover pq_signature_store cheap rejection and budgets"
```

---

### Task 2: Batch rejection and hybrid-leg digest binding

**Files:**
- Modify: `repos/bitshares-core/tests/tests/pq_signature_store_tests.cpp`

**Interfaces:**
- Consumes: `pq_signature_store::hybrid_leg_digest(fc::sha384, fc::sha384, std::vector<char>, fc::sha384) -> std::array<unsigned char,48>`.
- Produces: two cases, `ten_thousand_rejected_cheaply` and `hybrid_leg_digest_binding`.

- [ ] **Step 1: Write the failing tests**

```cpp
BOOST_AUTO_TEST_CASE( ten_thousand_rejected_cheaply )
{
   pq_signature_store store( 20000, 1000000000 );
   store.add( make_sig( 0, 0x51, 4627 ) );

   auto start = fc::time_point::now();
   for( int i = 0; i < 50000; ++i )
      expect_sig_exception<pq_signature_over_length>( [&]{ store.add( make_sig( 0, 0x52, 4626 ) ); } );
   auto elapsed = fc::time_point::now() - start;

   BOOST_CHECK_EQUAL( store.size(), 1u );                 // no accepted growth
   BOOST_CHECK_LT( elapsed.count(), 1000000 );            // under one second in microseconds
}

BOOST_AUTO_TEST_CASE( hybrid_leg_digest_binding )
{
   fc::sha384 chain_id; std::fill( chain_id.data(), chain_id.data() + chain_id.data_size(), 0x61 );
   fc::sha384 tx_digest; std::fill( tx_digest.data(), tx_digest.data() + tx_digest.data_size(), 0x62 );
   fc::sha384 key_ref; std::fill( key_ref.data(), key_ref.data() + key_ref.data_size(), 0x63 );
   std::vector<char> classical( 65, 0x64 );

   auto base = pq_signature_store::hybrid_leg_digest( chain_id, tx_digest, classical, key_ref );
   auto again = pq_signature_store::hybrid_leg_digest( chain_id, tx_digest, classical, key_ref );
   BOOST_CHECK( base == again );

   auto flipped = classical; flipped[0] ^= 0x01;
   BOOST_CHECK( base != pq_signature_store::hybrid_leg_digest( chain_id, tx_digest, flipped, key_ref ) );

   auto other_key = key_ref; other_key.data()[0] ^= 0x01;
   BOOST_CHECK( base != pq_signature_store::hybrid_leg_digest( chain_id, tx_digest, classical, other_key ) );

   auto other_tx = tx_digest; other_tx.data()[0] ^= 0x01;
   BOOST_CHECK( base != pq_signature_store::hybrid_leg_digest( chain_id, other_tx, classical, key_ref ) );
}
```

- [ ] **Step 2: Run the tests to verify they pass or fail on a real defect**

Run: `GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./build/tests/chain_test --run_test=pq_signature_store_tests`
Expected: PASS, unless the digest does not bind one of its inputs, in which case fix `hybrid_leg_digest`.

- [ ] **Step 3: Commit**

```bash
git add tests/tests/pq_signature_store_tests.cpp \
        libraries/protocol/src/pq_authorization.cpp
git commit -m "test(protocol): cover pq_signature_store batch rejection and hybrid digest"
```

---

### Task 3: Full-suite regression and evidence

**Files:**
- Modify: `repos/bitshares-core/TODO.md` (check the RF-004 sub-item)
- Modify: `repos/bitshares-core/FIXME.md` (only if Task 1 or 2 fixed a defect)

- [ ] **Step 1: Rebuild and run the neighbouring suites**

Run each, expect exit 0:

```bash
GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./build/tests/chain_test --run_test=operation_unit_tests
GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./build/tests/chain_test --run_test=wire_corpus_tests
GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./build/tests/chain_test --run_test=pq_gated_fields_tests
GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./build/tests/chain_test --run_test=registry_tests
GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./build/tests/chain_test --run_test=pq_memo_tests
GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./build/tests/chain_test --run_test=governance_invariant_tests
GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./build/tests/chain_test --run_test=pq_signature_store_tests
```

- [ ] **Step 2: Update TODO.md**

Add a checked sub-item under RF-20261214-004 naming the suite, the case count, and the pass command. Keep the parent item open with the remaining seven suites listed.

- [ ] **Step 3: Commit**

```bash
git add TODO.md FIXME.md
git commit -m "docs(todo): record pq_signature_store coverage for RF-004"
```

---

## Self-Review

- Spec coverage: acceptance (Task 1), rejections (Task 1), SLH-DSA sets (Task 1), duplicate (Task 1), count cap (Task 1), byte cap (Task 1), accessors (Task 1), batch timing (Task 2), digest binding (Task 2), regression sweep and evidence (Task 3). Every spec case maps to a step.
- Type consistency: `pq_signature_store(uint32_t, uint64_t)`, `add(const pq_signature_type&)`, `size() -> uint32_t`, `total_bytes() -> uint64_t`, `hybrid_leg_digest(fc::sha384, fc::sha384, std::vector<char>, fc::sha384) -> std::array<unsigned char,48>` match the landed header.
- Review Focus tests are placed: empty SLH-DSA payload and unsupported parameter set in `slh_dsa_parameter_sets`; unchanged size after mass rejection in `ten_thousand_rejected_cheaply`.
- No step carries more than one action; fixes are conditional on a failing test.
