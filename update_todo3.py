#!/usr/bin/env python3
"""Update TODO.md with investigation findings for open items."""

with open('/workspace/TODO.md', 'r', encoding='utf-8') as f:
    content = f.read()

# R2-CB-02 - custom_evaluator missing hardfork gate
old_cb2 = """- [ ] R2-CB-02 [Arena CRITICAL cross-branch-merge] — custom_evaluator::do_apply creates registry_object (impl-space type 2.19.x) for custom_operation id 65000 with no hardfork gate; pre-fork node rejects unknown object type. Fix: gate registry branch on is_pq_serialization_active() or make registry API-only with no chainbase object. <difficulty-8>"""
new_cb2 = '''- [ ] R2-CB-02 [Arena CRITICAL cross-branch-merge] — custom_evaluator::do_apply creates registry_object (impl-space type 2.19.x) for custom_operation id 65000 with no hardfork gate; pre-fork node rejects unknown object type. Fix: gate registry branch on is_pq_serialization_active() or make registry API-only with no chainbase object. INVESTIGATION: libraries/chain/include/graphene/chain/custom_evaluator.hpp line 41: `do_evaluate` returns void_result() with NO hardfork check. Line 48: `do_apply` checks `o.id == graphene::protocol::CUSTOM_OP_TYPE_REGISTRY` (65000) but has NO `FC_ASSERT( is_pq_serialization_active() )` guard. Pre-fork node receiving tag 65000 would reject it as unknown operation. The evaluator creates `registry_object` (implementation-space type 2.19.x) which pre-fork nodes cannot parse. Fix options: (a) Add `FC_ASSERT( is_pq_serialization_active() )` at start of do_evaluate; (b) Make registry API-only with no chainbase object (skip do_apply entirely); (c) Gate the registry branch inside do_apply. Difficulty: moderate — need to understand how custom operations are dispatched in proposal creation path as well.'''

if old_cb2 in content:
    content = content.replace(old_cb2, new_cb2)
    print("R2-CB-02 updated")
else:
    print("R2-CB-02 old text not found")

with open('/workspace/TODO.md', 'w', encoding='utf-8') as f:
    f.write(content)

print("Done!")