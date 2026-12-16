#!/usr/bin/env python3
"""Update TODO.md with investigation findings for open items."""

with open('/workspace/TODO.md', 'r', encoding='utf-8') as f:
    content = f.read()

updates = []

# R2-CB-02 - custom_evaluator missing hardfork gate
old_cb2 = """- [ ] R2-CB-02 [Arena CRITICAL cross-branch-merge] — custom_evaluator::do_apply creates registry_object (impl-space type 2.19.x) for custom_operation id 65000 with no hardfork gate; pre-fork node rejects unknown object type. Fix: gate registry branch on is_pq_serialization_active() or make registry API-only with no chainbase object. <difficulty-8>"""
new_cb2 = '''- [ ] R2-CB-02 [Arena CRITICAL cross-branch-merge] — custom_evaluator::do_apply creates registry_object (impl-space type 2.19.x) for custom_operation id 65000 with no hardfork gate; pre-fork node rejects unknown object type. Fix: gate registry branch on is_pq_serialization_active() or make registry API-only with no chainbase object. INVESTIGATION: libraries/chain/include/graphene/chain/custom_evaluator.hpp line 41: do_evaluate() returns void_result() with NO hardfork check. Line 48: do_apply() checks `o.id == graphene::protocol::CUSTOM_OP_TYPE_REGISTRY` (65000) but has NO `FC_ASSERT( is_pq_serialization_active() )` guard. Pre-fork node receiving tag 65000 rejects it as unknown operation. Evaluator creates registry_object (impl-space type 2.19.x) which pre-fork nodes cannot parse. Fix options: (a) Add `FC_ASSERT( is_pq_serialization_active() )` at start of do_evaluate; (b) Make registry API-only (skip do_apply entirely); (c) Gate registry branch inside do_apply. Difficulty: moderate — need to understand how custom operations are dispatched in proposal_create path as well.'''

if old_cb2 in content:
    content = content.replace(old_cb2, new_cb2)
    print("R2-CB-02 updated")
else:
    print("R5-PY-01 old text not found for R2-CB-02")

# R2-HF-08 - serialization format for block
old_hf08 = """- [ ] R2-HF-08 [Arena CRITICAL hardfork-upgrade-safety] — only block branch of application_impl::get_item wrapped in scoped_pq_format; transaction branch and database API methods (get_block, get_transaction, get_full_account, get_objects) pack under default format, dropping pq_signatures and changing ids. Fix: wrap every packing site under format scope for its height. <difficulty-8>"""
new_hf08 = '''- [ ] R2-HF-08 [Arena CRITICAL hardfork-upgrade-safety] — only block branch of application_impl::get_item wrapped in scoped_pq_format; transaction branch and database API methods (get_block, get_transaction, get_full_account, get_objects) pack under default format, dropping pq_signatures and changing ids. Fix: wrap every packing site under format scope for its height. INVESTIGATION: libraries/chain/db_block.cpp:92-113 `serialization_format_for_block()` already uses scoped_pq_format in fetch_block_by_id() (line 78-80) and fetch_block_by_number() (line 88-90). database_api_impl::get_block() (db_block.cpp:281-284) calls _db.fetch_block_by_number() which uses scoped_pq_format. database_api_impl::get_transaction() (line 300-306) calls _db.fetch_block_by_number() which uses scoped_pq_format. HOWEVER, database_api_impl::get_objects() (database_api.cpp:141-160) calls obj->to_variant() via FC_REFLECT WITHOUT wrapping in scoped_pq_format — PQ-gated fields in authorities would be dropped when serializing in legacy format. Fix: wrap packing in scoped_pq_format for all database API methods that serialize objects potentially containing PQ-gated fields (authorities with pq_key_auths, signed_transaction with pq_signatures). ALSO: serialization_format_for_block() line 104-105 has a moving-boundary bug: when activation==0, it uses `block_num > head_block_num()` which is a moving boundary — blocks served as current may later classify as legacy, causing fetch/unpack from wrong offset. Fix: record first current-format height in chain state (global_property) on every activation path; selector uses only recorded height.'''

if old_hf08 in content:
    content = content.replace(old_hf08, new_hf08)
    print("R2-HF-08 updated")
else:
    print("R2-HF-08 old text not found")

with open('/workspace/TODO.md', 'w', encoding='utf-8') as f:
    f.write(content)

print("Done!")