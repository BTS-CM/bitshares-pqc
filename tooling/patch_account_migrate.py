import sys

with open('/workspace/repos/bitshares-core/libraries/protocol/account.cpp', 'r') as f:
    content = f.read()

old = """   validate_special_authority( *extensions.value.active_special_authority );
}

share_type account_upgrade_operation::calculate_fee(const fee_params_t& k) const"""

new = """   validate_special_authority( *extensions.value.active_special_authority );
}

share_type account_migrate_pq_operation::calculate_fee( const fee_params_t& k )const
{
   return k.fee;
}

void account_migrate_pq_operation::validate()const
{
   FC_ASSERT( account != GRAPHENE_TEMP_ACCOUNT );
   FC_ASSERT( fee.amount >= 0 );
   FC_ASSERT( account != account_id_type() );

   bool has_action = (
         owner.valid()
      || active.valid()
      || new_memo_key.valid()
      );

   FC_ASSERT( has_action, "account_migrate_pq_operation requires at least one key to update" );

   if( owner )
   {
      FC_ASSERT( owner->num_auths() != 0 );
      FC_ASSERT( owner->address_auths.size() == 0 );
      FC_ASSERT( !owner->is_impossible(), "cannot set an impossible owner authority threshold" );
   }
   if( active )
   {
      FC_ASSERT( active->num_auths() != 0 );
      FC_ASSERT( active->address_auths.size() == 0 );
      FC_ASSERT( !active->is_impossible(), "cannot set an impossible active authority threshold" );
   }
}

share_type account_upgrade_operation::calculate_fee(const fee_params_t& k) const"""

if old not in content:
    print("ERROR: old string not found!", file=sys.stderr)
    sys.exit(1)

content = content.replace(old, new, 1)

with open('/workspace/repos/bitshares-core/libraries/protocol/account.cpp', 'w') as f:
    f.write(content)

print("Done")
